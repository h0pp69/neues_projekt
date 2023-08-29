# basic imports
import logging
import sys
import os
import warnings
import argparse
import shutil

# ignore warnings
warnings.simplefilter("ignore")

# load base dir for usage of pyinstaller
if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.abspath("")
    
#searching recordeSaver.exe
converter = os.path.join(BASE_DIR, "recordSaver.exe")
# not found if not exe app
try:
    if os.path.isfile(converter):
        shutil.copyfile(converter, ".\\recordSaver.exe")
except:
    pass

print("BASE ==== " + BASE_DIR)

# initialize argument parser
parser = argparse.ArgumentParser(description='Webcam Trigger arguments')
parser.add_argument("-d", "--DEBUG", dest='debug', help="Debug-Modus", type=bool, required=False, default=False)
parser.add_argument("-c", "--CONFIG_PATH", dest='config_path', help="Path to config file", type=str, required=False, default='.\config\config.yml')
parser.add_argument("-l", "--LOG_PATH", dest='log_path', help="Path to log directory", type=str, required=False, default='.\logs')
parser.add_argument("-al", "--AUTO_LINK", dest='auto_link', help="Auto_link videos", type=str, required=False, default='overwrite')
args, unknown = parser.parse_known_args()

# load default values
CONFIG_PATH = args.config_path
LOG_PATH = args.log_path
AUTO_LINK = args.auto_link
DEFAULT_SAVE_PATH =  os.path.join(BASE_DIR, "/TEMP/faults/")
DEFAULT_MAX_SPACE = 3.0 # maximum file storage size in GB
DEFAULT_LOG_STATUS_TIMEOUT = 60 # Timeout for sending status messges in seconds
DEFAULT_SUB_PROCESS_TIMEOUT = 180 #Timeout for subprocess, if expired subprocess will be killed
DEFAULT_STORE_TIME = 30 # Time for Axis Camera to wait for storing to Memory in seconds
DEFAULT_USER_PWD = ("","")
DEFAULT_CONSOLE_LOGLEVEL = logging.INFO
DEFAULT_FILE_LOGLEVEL = logging.WARNING
DEFAULT_THREAD_WAIT_TIME = 2 # time for each thread iteration in seconds
DEFAULT_OPC_UA_SECURITY_POLICY = "Basic256Sha256" # Basic128Rsa15, Basic256 or Basic256Sha256
DEFAULT_OPC_UA_SECURITY_MODE = "SignAndEncrypt" # Sign or SignAndEncrypt
UNKNOWN_ARGUMENTS = None if len(unknown) == 0 else f"Unknown arguments {str(unknown)} - use -h for Help"

# debugging
DEBUG_PROJ = args.debug
if DEBUG_PROJ:
    DEFAULT_LOG_STATUS_TIMEOUT = 2
    DEFAULT_CONSOLE_LOGLEVEL = logging.DEBUG
    DEFAULT_FILE_LOGLEVEL = logging.DEBUG

# delete old file
KEEP_UNCONVERTED_FILE = "keep_old" in sys.argv