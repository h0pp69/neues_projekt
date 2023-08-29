import os
import logging
from .LoggerFunctions import apply_file_handler, add_loglevel

# initialize logger
def init(logpath=r'.\logs'):

    # apply handlers
    apply_file_handler(logger, os.path.join(logpath, "webcamMonitoring.log"))

    # set last resort (will be used from other loggers when exceptions are occuring)
    logging.lastResort = logging.FileHandler(os.path.join(logpath, "submodules.log"))

# add loglevel
add_loglevel("SUCCESS", level_num=logging.WARNING + 1)

# logger
logger = logging.getLogger("LTWRecordSaver")