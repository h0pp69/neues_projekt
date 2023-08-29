# EXTEND LIBRARY TO INSTALLED GENERATOR VERSION --------------------------------
import sys
sys.path.extend([r'C:\Program Files\LTW\TIAHelper\TIAGenerator_V2_0_6'])

# VERSION
VERSION = "0.0.0"
print("Starte MFS- v" + VERSION)

# startup checks
import lib.StartUp.startupCheck as startUp
startUp.init("MFS-", VERSION)

# dialog manager
from lib.DialogManager import dialog_manager
dialog_manager.set_db_path(r"_Config\dialogDatabase.db")
dialog_manager.version = VERSION

# config
from library.MfsMinus.Watcher import OpcUa
opc = OpcUa("10.1.1.12")

print("p")