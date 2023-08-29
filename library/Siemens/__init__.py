import os
from library import BASE_DIR

__filepath = os.path.split(os.path.relpath(__file__))[0]

# path to certificate
SIEMENS_OPC_KEY_PATH = os.path.join(BASE_DIR, "key.pem")
SIEMENS_OPC_CERT_PATH = os.path.join(BASE_DIR, "cert.pem")

# check path
if not os.path.exists(SIEMENS_OPC_KEY_PATH): SIEMENS_OPC_KEY_PATH = os.path.join(BASE_DIR, __filepath, "key.pem")
if not os.path.exists(SIEMENS_OPC_CERT_PATH): SIEMENS_OPC_CERT_PATH = os.path.join(BASE_DIR, __filepath, "cert.pem")
