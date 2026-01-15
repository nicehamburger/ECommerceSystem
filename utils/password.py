# Password hashing functions

import hashlib

def init_password_globals():
    pass

def hash_password(password):
    # We hash the password with SHA-256
    alg = hashlib.sha256()
    alg.update(password.encode('utf-8'))
    return alg.hexdigest()

def verify_password(password, stored):
    # We hash the given password and compare to the stored hex digest
    try:
        alg = hashlib.sha256()
        alg.update(password.encode('utf-8'))
        return alg.hexdigest() == stored
    except Exception:
        return False