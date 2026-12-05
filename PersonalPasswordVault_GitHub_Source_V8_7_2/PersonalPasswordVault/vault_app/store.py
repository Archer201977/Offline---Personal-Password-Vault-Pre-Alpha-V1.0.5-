import json, os, secrets, base64
from pathlib import Path
from argon2.low_level import hash_secret_raw, Type
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAGIC1=b'PVLT1'
MAGIC2='PVLT2'
class VaultError(Exception): pass

def b64(x): return base64.b64encode(x).decode('ascii')
def unb64(x): return base64.b64decode(x.encode('ascii'))
def derive(secret, salt):
    return hash_secret_raw(secret.encode('utf-8'), salt, time_cost=3, memory_cost=65536, parallelism=2, hash_len=32, type=Type.ID)
def norm_answers(answers):
    return '\\x1f'.join(' '.join(a.strip().casefold().split()) for a in answers)
def _atomic_write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    with open(tmp,'wb') as f:
        f.write(raw); f.flush(); os.fsync(f.fileno())
    os.replace(tmp,path)
def _encrypt_payload(dek, payload):
    nonce=secrets.token_bytes(12)
    ct=AESGCM(dek).encrypt(nonce, json.dumps(payload,ensure_ascii=False).encode(), MAGIC2.encode())
    return {'data_nonce':b64(nonce),'ciphertext':b64(ct)}
def _wrap(dek, secret, purpose):
    salt=secrets.token_bytes(16); nonce=secrets.token_bytes(12)
    key=derive(secret,salt)
    wrapped=AESGCM(key).encrypt(nonce,dek,purpose.encode())
    return {'salt':b64(salt),'nonce':b64(nonce),'wrapped':b64(wrapped)}
def _unwrap(blob, secret, purpose):
    try: return AESGCM(derive(secret,unb64(blob['salt']))).decrypt(unb64(blob['nonce']),unb64(blob['wrapped']),purpose.encode())
    except Exception as e: raise VaultError('The password or recovery answers were not correct.') from e

def create(path, password):
    dek=secrets.token_bytes(32)
    envelope={'format':MAGIC2,'master':_wrap(dek,password,'master'),'recovery':None,**_encrypt_payload(dek,{'entries':[],'settings':{'vault_name':'Personal Password Vault','subtitle':'Your private space for account credentials','theme':'Dark','accent':'#7187ed','categories':['General','Work','Personal','Finance','Social','Gaming','Other']}})}
    _atomic_write(path,json.dumps(envelope).encode())

def _load_v2(path, secret, mode='master'):
    try:
        env=json.loads(path.read_text('utf-8'))
        if env.get('format')!=MAGIC2: raise ValueError()
        if mode=='master': dek=_unwrap(env['master'],secret,'master')
        else:
            if not env.get('recovery'): raise VaultError('Recovery has not been configured for this vault.')
            dek=_unwrap(env['recovery']['wrap'],secret,'recovery')
        plain=AESGCM(dek).decrypt(unb64(env['data_nonce']),unb64(env['ciphertext']),MAGIC2.encode())
        data=json.loads(plain)
        return env,dek,data
    except VaultError: raise
    except Exception as e: raise VaultError('Could not unlock the vault. Check your password or vault file.') from e

def load(path,password):
    raw=path.read_bytes()
    if raw.startswith(MAGIC1):
        try:
            i=len(MAGIC1); salt=raw[i:i+16]; nonce=raw[i+16:i+28]; ct=raw[i+28:]
            plain=AESGCM(derive(password,salt)).decrypt(nonce,ct,MAGIC1)
            data=json.loads(plain)
            return data['entries'], {'vault_name':'Personal Password Vault','subtitle':'Your private space for account credentials','theme':'Dark','accent':'#7187ed'}, None, True
        except Exception as e: raise VaultError('Could not unlock the vault. Check the password or vault file.') from e
    env,dek,data=_load_v2(path,password)
    return data.get('entries',[]),data.get('settings',{}),env.get('recovery'),False

def save(path,password,entries,settings,recovery=None):
    if path.exists():
        raw = path.read_bytes()
        if raw.startswith(MAGIC1):
            # Legacy vaults are upgraded only after a successful unlock.
            dek = secrets.token_bytes(32)
            env = {'format': MAGIC2, 'master': _wrap(dek, password, 'master'), 'recovery': None}
        else:
            # PVLT2 is a JSON envelope, not a literal MAGIC2 byte prefix.
            # Always unwrap the existing data key so recovery remains valid.
            env, dek, _ = _load_v2(path, password)
    else:
        dek = secrets.token_bytes(32)
        env = {'format': MAGIC2, 'master': _wrap(dek, password, 'master'), 'recovery': None}
    if recovery is not None:
        env['recovery'] = recovery
    env.update(_encrypt_payload(dek, {'entries': entries, 'settings': settings}))
    _atomic_write(path, json.dumps(env).encode())

def setup_recovery(path,password,entries,settings,questions,answers):
    if len(questions)!=3 or len(answers)!=3 or any(not q.strip() or not a.strip() for q,a in zip(questions,answers)):
        raise VaultError('Please provide three questions and three answers.')
    if path.read_bytes().startswith(MAGIC1):
        # Upgrade the legacy vault after it has been successfully unlocked.
        dek=secrets.token_bytes(32)
    else: env,dek,_=_load_v2(path,password)
    recovery_secret=norm_answers(answers)
    rec={'questions':[q.strip() for q in questions], 'wrap':_wrap(dek,recovery_secret,'recovery')}
    env={'format':MAGIC2,'master':_wrap(dek,password,'master'),'recovery':rec}
    env.update(_encrypt_payload(dek,{'entries':entries,'settings':settings}))
    _atomic_write(path,json.dumps(env).encode())
    return rec

def recover(path,answers,new_password):
    env,dek,data=_load_v2(path,norm_answers(answers),'recovery')
    env['master']=_wrap(dek,new_password,'master')
    env.update(_encrypt_payload(dek,data))
    _atomic_write(path,json.dumps(env).encode())
    return data.get('entries',[]),data.get('settings',{}),env.get('recovery')

def change_password(path,old_password,new_password):
    env,dek,data=_load_v2(path,old_password)
    env['master']=_wrap(dek,new_password,'master')
    env.update(_encrypt_payload(dek,data))
    _atomic_write(path,json.dumps(env).encode())
