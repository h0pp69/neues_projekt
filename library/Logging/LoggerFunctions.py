import os
from logging.handlers import TimedRotatingFileHandler
import logging

def add_loglevel(level_name, level_num=logging.INFO + 1, methodname=None):
    """
    add loglevel to python logging

    Args:
        level_name: name of the new loglevel (Like ERROR, DEBUG, INFO, etc.)
        level_num: level number of the new loglevel (low number means low prio)
        methodname: methodname (optional) if method should be different from level_name
        
        return: handler
    """

    # get methodname
    if methodname is None:
        methodname = level_name.lower()

    # add loglevel
    logging.addLevelName(level_num, level_name.upper())

    # log function
    def logfunc(self, message, *args, **kws):
        self._log(level_num, message, args, **kws)

    # add log function
    setattr(logging.Logger, methodname, logfunc)

def apply_file_handler(logger, logpath, loglevel=logging.INFO):
    """
    apply a file handler to the specified logger

    @logger: logger that should be used
    @logpath: path to the logfile
    @loglevel: loglevel that will be used (lower levels will be ignored)
    """

    # init logger - set up logging to file
    os.makedirs(os.path.split(logpath)[0], exist_ok=True)

    # filehandler
    handler = TimedRotatingFileHandler(
        filename=logpath, 
        when='D', 
        interval=1, 
        backupCount=30, 
        atTime='midnight', 
        encoding='utf-8',
        )
    
    # set format
    logformat = "%(asctime)-15s ::%(levelname)-8s ::%(lineno)-6s ::%(module)-20s ::%(threadName)-20s ::%(message)s"
    handler.setFormatter(logging.Formatter(logformat))

    # set loglevel
    handler.setLevel(loglevel)

    # apply
    logger.addHandler(handler)
    return handler
