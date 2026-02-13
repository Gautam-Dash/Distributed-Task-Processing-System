import redis
import sys

try:
    c = redis.from_url('redis://localhost:6379/0')
    ok = c.ping()
    print('OK' if ok else 'NO')
except Exception as e:
    print('ERR:' + str(e))
    sys.exit(0)
