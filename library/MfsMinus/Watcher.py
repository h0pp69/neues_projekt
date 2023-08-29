from opcua import ua
from library.Siemens.SiemensOpcUa import SiemensUaClient
from library.Siemens import SIEMENS_OPC_CERT_PATH, SIEMENS_OPC_KEY_PATH
from library.MfsMinus.StorageHandler import StorageHandler, LoadUnit
import base64
from time import sleep
import re
from library.Config.Standard import INFOCODES, TA_STATUS
from library.Config.Default import DEFAULT_DESTINATION, DEFAULT_HANDLING_DEVICE, DEFAULT_LE_TYPE

DEFAULT_OPC_UA_SECURITY_POLICY = "Basic256Sha256" # Basic128Rsa15, Basic256 or Basic256Sha256
DEFAULT_OPC_UA_SECURITY_MODE = "SignAndEncrypt" # Sign or SignAndEncrypt
DEFAULT_USER_PWD = ("","")

class OpcUa:
    
    def __init__(self, ip, credentials=None, port=4840, session_timeout=30000) -> None:
        
        # set attributes
        self.port = port
        self.session_timeout = session_timeout
        self.ip = ip
        self.status = None
        self.handover_pos = {}
        self.orders = {}
        self.order_status = ""

        # storage handler
        self.storage = StorageHandler("lagerbestand.db")        

        # get credentials
        self.__user, self.__password = DEFAULT_USER_PWD
        self.parse_credentials(credentials)

        # get client
        self.opcClient =  SiemensUaClient(self.opcUaConnectionParams)
        self.browse_nodes()

        # check orders
        while True:
            self.check_orders()
            sleep(1)

    def browse_nodes(self):

        # subscribe status
        status = self.opcClient.get_node('ns=3;s="dbMfsMinus"."status"')
        self.opcClient.create_subscription(1500, status, lambda n,v,d: self.status_update(v))
        sleep(2)
        
        # subscribe to orders
        orders = self.opcClient.get_node('ns=3;s="dbMfsMinus"."auftraege"')
        self.opcClient.create_subscription(1500, orders, lambda n,v,d: self.order_update(n, v))

        # subscribe handover positions
        handover = self.opcClient.get_node('ns=3;s="dbMfsMinus"."uebergaben"')
        self.opcClient.create_subscription(1500, handover, lambda n,v,d: self.handover_update(v))
        
    def status_update(self, val): 
        self.status = val
    
    def handover_update(self, handover):
        
        try:
            
            # get handover positions
            if type(handover) is not list: handover = [handover]

            for handover_pos in handover:
                
                # valid
                if handover_pos.automatikAus or not handover_pos.bereit: continue

                # check positions
                positions = handover_pos.pos
                if type(positions) is not list: positions = [positions]
                for pos in positions:
                    if pos.leNummer == '': continue
                    self.update_le(le_nr=pos.leNummer, le_type=pos.leTyp, ap=pos.name, status="ready")
                
        except Exception as e:
            print(e)

    def order_update(self, node, orders):
        
        # orders
        if type(orders) is not list: orders = [orders]

        # node children
        order_nodes = node.get_children()
        if type(order_nodes) is not list: order_nodes = [order_nodes]

        # update all orders
        for i, order in enumerate(orders):
            self.orders[order_nodes[i]] = order

    def update_le(self, le_nr, le_type="", ap=None, dest=None, handling_device="", status=None):
        
        # get load unit
        load_unit = self.storage.fetch_le(le_nr)

        # create load unit
        if load_unit is None:
            
            # use default
            if handling_device == "": handling_device = DEFAULT_HANDLING_DEVICE
            if dest is None: dest = DEFAULT_DESTINATION
            if le_type == "": le_type = DEFAULT_LE_TYPE

            # create load unit
            self.storage.create_le(LoadUnit(le_nr, ap, le_type, dest, handling_device))
            return
        
        # update
        self.storage.update_le(LoadUnit(
            le_nr, 
            type = le_type, 
            actual_position = ap, 
            destination = dest, 
            handling_device = handling_device,
            status = status
        ))

    def check_orders(self):
        
        # print status
        print(self.__repr__(), end="\r")
        
        # no connection
        if self.status is None:
            self.order_status = "No connection to plc"
            return
        
        # error on crane
        if self.status.hand or self.status.stoerung:
            self.order_status = "Crane not ready"
            return
        
        # order error
        if self.status.idxHmiInfocode > 1:
            self.order_status = f"Order error occured (Infocode: {self.status.idxHmiInfocode} = {INFOCODES.get(str(self.status.idxHmiInfocode), 'nicht gefunden')})"
            return
        
        if self.status.idxTaStatus > 1:
            self.order_status = f"Order error occured (Auftragsstatus: {self.status.idxTaStatus} = {TA_STATUS.get(str(self.status.idxTaStatus), 'nicht gefunden')})"
            return
        
        # order active
        if self.status.taAktiv:
            self.order_status = "Order is active"
            return
                    
        # get next orders
        orders = self.storage.next_orders()
        
        # no orders
        if len(orders) == 0: 
            self.order_status = "No orders"
            return
        
        # order with wrong status
        for order in orders:
            if not self.order_valid(order):
                self.order_status = "Order not valid - check order status"
                return

                
        # free orders
        buffer = next((k for k,v in self.orders.items() if v.leNr == ''), None)
        if buffer is None:
            self.order_status = "No buffer available on PLC"
            return
        
        # get load units
        load_units = self.status.le
        if type(load_units) is not list: load_units = [load_units]
        
        # order is on crane
        if orders[0].status == "picking":
            order = next((order for order in orders if order.number in load_units), None)
            if order is None:
                self.order_status = "Waiting for Load unit arriving on crane"
                return
            self.storage.update_le(LoadUnit(number=order.number, actual_position=order.handling_device, status="on_board"))
            return
                        
        # order is on destination
        elif orders[0].status == "drop":
            
            order = next((order for order in orders if order.number in load_units), None)
            if order is not None:
                self.order_status = "Waiting for Load unit arriving at destination"
                return
            
            for order in orders:
                self.storage.update_le(LoadUnit(number=order.number, status="finished", actual_position=order.destination))
            return
                    
        # just use next order
        else:
            order = next(order for order in orders)

        # create order
        drop_order = order.actual_position == order.handling_device
        new_order = {
            'sp': order.actual_position,
            'zp': order.destination if drop_order else order.handling_device,
            'leTyp': order.type,
            'leNr': order.number,
        }

        # update
        try:
            for c in buffer.get_children():
                key = re.search('"([a-zA-Z]*)"$', c.nodeid.Identifier).groups()[0]
                if key in new_order:
                    act_value = c.get_data_value()
                    act_value.Value = ua.Variant(new_order[key], ua.VariantType.String)
                    new_value = ua.DataValue(ua.Variant(new_order[key], ua.VariantType.String))
                    c.set_value(new_value)
        except: pass

        # update status
        status = 'drop' if drop_order else 'picking'
        self.storage.update_le(LoadUnit(number=order.number, status=status))
        self.order_status = "Order sent to crane"

    def order_valid(self, order:LoadUnit):
        
        # prepare
        is_empty = lambda x: x is None or x == ''

        # check fields
        if is_empty(order.destination): status = "destination is empty"
        elif is_empty(order.type): status = "load unit type is empty"
        elif is_empty(order.handling_device): status = "handling device is empty"
        elif is_empty(order.actual_position): status = "actual position is empty"
        elif order.actual_position == order.destination: status = "order already reached its destination"
        else: return True

        # update status
        self.storage.update_le(LoadUnit(number=order.number, status=status))
        return False

    @property
    def opcUaConnectionParams(self):
        return {
            "ip": str(self.ip),
            "port": str(self.port),
            "security": str(self.security),
            "user": self.user,
            "password": self.password
        }

    @property
    def security(self):
        if self.user == DEFAULT_USER_PWD[0]: return ""

        return ",".join([
            DEFAULT_OPC_UA_SECURITY_POLICY,
            DEFAULT_OPC_UA_SECURITY_MODE,
            SIEMENS_OPC_CERT_PATH,
            SIEMENS_OPC_KEY_PATH
        ])

    def create_node_id(self, varname):
        return f'ns=3;s={varname}'
    
    
    # parse credentials
    def parse_credentials(self, credentials):

        # nothing set
        if credentials is None: return

        # already split
        if type(credentials) is tuple:
            if len(credentials) == 2: 
                self.__user, self.__password = credentials
                return
            
        # try decoding
        try:
            b64decoded = base64.b64decode(str(credentials))
            self.__user, self.__password = b64decoded.decode("utf-8").split(":")
        except:
                
            # user/pwd
            cred = credentials.split(":")

            # valid
            if len(cred) == 2:
                self.__user, self.__password = cred

    @property
    def user(self): return self.__user

    @property
    def password(self): return self.__password

    def __repr__(self) -> str:
        opc = 'connected' if self.status is not None else 'disconnected' 
        return f"<OrderManager OPC:{opc} | order:{self.order_status}>"