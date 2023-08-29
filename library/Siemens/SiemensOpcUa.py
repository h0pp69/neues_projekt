import threading
from opcua import ua, Client, Node
from opcua.common.utils import NotEnoughData
from library.Logging import logger

#Leeres Objekt
class EmptyObject:
    pass

# UA Client für Siemens SPS
class SiemensUaClient(Client):
    def __init__(self, cfg: dict):
        self.subs = {}

        super().__init__('opc.tcp://' + cfg['ip'] + ':' + cfg['port'])

        self.secure_channel_timeout = 5000
        self.session_timeout = 5000
        self.keep_alive_timeout = min(self.session_timeout, self.secure_channel_timeout) * 0.0007
        self.connected = False
        self._stopped = False
        
        if cfg['security'] != '':
            super().set_security_string(cfg['security'])
            self.application_uri = 'urn:example.org:FreeOpcUa:python-opcua'

        if cfg['user'] != '':
            super().set_user(cfg['user'])

            if 'password' in cfg:
                super().set_password(cfg['password'])

        self.keep_alive_timer = threading.Timer(self.keep_alive_timeout, self.keep_alive)
        
        self.connect()
        super().load_type_definitions()
        self.keep_alive()
        
    def connect(self):
        try:
            super().connect()
            self.keepalive.stop()
            self.keepalive.join()
            self.connected = True
            logger.success('Connection to OPC UA Server successfull.')
        except:
            try:
                self.connected = False
                super().disconnect()
            except:
                pass

            raise Exception('Connection to OPC UA Server failed.')
    
    def disconnect(self):
        self.keep_alive_timer.cancel()
        
        try:
            super().disconnect()
            logger.debug('Connection to OPC UA Server successfully terminated.')
        
        except:
            pass
        
    def keep_alive(self):
        try:
            self.get_node(ua.FourByteNodeId(ua.ObjectIds.Server_ServerStatus_State)).get_value()
        except:
            logger.error('Reconnecting to OPC UA Server after timeout.')

            try:
                self.connected = False
                self.disconnect()
            except:
                pass

            try:
                self.connect()

                for e in self.subs:
                    try:
                        self.subs[e]['sub'].unsubscribe(self.subs[e]['handle'])
                    except:
                        pass

                    try:
                        self.subs[e]['sub'] = super().create_subscription(self.subs[e]['period'], SubHandler(self.subs[e]['func']))
                        self.subs[e]['handle'] = self.subs[e]['sub'].subscribe_data_change(e) 
                    except:
                        pass
            except:
                pass

        self.keep_alive_timer = threading.Timer(self.keep_alive_timeout, self.keep_alive)
        self.keep_alive_timer.start()
        if self._stopped:
            self.connected = False
            self.keep_alive_timer.cancel()

    def get_node(self, nodeid):
        return SiemensUaNode(self.uaclient, nodeid)

    def get_node_org(self, nodeid):
        return Node(self.uaclient, nodeid)

    def create_subscription(self, period, node, func):
        if node in self.subs:
            try:
                self.subs[node]['sub'].unsubscribe(self.subs[node]['handle'])
            except:
                pass

            self.subs.pop(node)
        
        self.subs[node] = {}
        self.subs[node]['sub'] = super().create_subscription(period, SubHandler(func))
        self.subs[node]['handle'] = self.subs[node]['sub'].subscribe_data_change(node) 
        self.subs[node]['period'] = period
        self.subs[node]['func'] = func
        
        logger.debug("Node successfull subscribed.")
        

    def unsubscribe(self, node):
        if node in self.subs:
            try:
                self.subs[node]['sub'].unsubscribe(self.subs[node]['handle'])
            except:
                pass

            self.subs.pop(node)
            logger.debug("Node successfull unsubscribed.")

    def stopit(self):
        self.connected = False
                        
        self.keepalive.stop()
        self._stopped = True
        try:
            for sub in self.subs:
                self.unsubscribe(sub)
        except:
            pass

# UA Node für Siemens SPS
class SiemensUaNode(Node):
    def __init__(self, server, nodeid):
        Node.__init__(self, server, nodeid)
    
    def get_child(self, path):
        return SiemensUaNode(self.server, super().get_child(path))

    def get_children(self):
        nodes = []

        for child in super().get_children():
            node = SiemensUaNode(self.server, child)
            nodes.append(node)
        
        return nodes

    def set_value(self, value):
        super().set_value(ua.DataValue(ua.Variant(value, self.get_data_type_as_variant_type())))

    def get_value(self):
        try:
            val = super().get_value()

        except NotEnoughData:
            logger.debug("not enough data")
            val = EmptyObject()

            for e in self.get_children():
                e_val = e.get_value()
                e_name = e.get_display_name().Text

                setattr(val, e_name, e_val)

                if isinstance(e_val, list):
                    setattr(val, e_name + '_Size', len(e_val))   

        for e in dir(val):
            if isinstance(getattr(val, e), list):
                continue
            if e + '_Size' not in dir(val):
                continue
            
            setattr(val, e, self.get_child(e).get_value())

        return val


# Subscription Handler
class SubHandler(object):
    def __init__(self, func):
        self.func = func

    def datachange_notification(self, node, val, data):
        thread = threading.Thread(target=self.func, args=(node, val, data))
        thread.start()