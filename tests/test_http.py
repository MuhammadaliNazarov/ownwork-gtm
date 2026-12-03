"""Exercise the actual HTTP request parser/handler without needing a listening port."""
import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from crm.store import initialize
from server import Handler, ROOT


class Connection:
    def __init__(self,request):
        self.request=io.BytesIO(request)
        self.response=bytearray()

    def makefile(self,*_args):
        return self.request

    def sendall(self,body):
        self.response.extend(body)


class QuietHandler(Handler):
    def log_message(self,*args):
        pass


class HttpTests(unittest.TestCase):
    def setUp(self):
        folder=ROOT/'.local'
        folder.mkdir(exist_ok=True)
        temp=tempfile.TemporaryDirectory(dir=folder)
        self.addCleanup(temp.cleanup)
        self.db=Path(temp.name)/'http.sqlite3'
        initialize(self.db)

    def request(self,method,path,body=None,headers=None):
        raw=json.dumps(body).encode() if body is not None else b''
        values={'Host':'127.0.0.1:4317','Content-Type':'application/json','Content-Length':str(len(raw)),**(headers or {})}
        text=f'{method} {path} HTTP/1.1\r\n'+''.join(f'{k}: {v}\r\n' for k,v in values.items())+'\r\n'
        conn=Connection(text.encode()+raw)
        QuietHandler(conn,('127.0.0.1',11000),SimpleNamespace(server_port=4317,db_path=self.db))
        header,body=conn.response.split(b'\r\n\r\n',1)
        return int(header.split()[1]),body.decode()

    def test_normal_http_entry_points(self):
        for path in ('/','/app.js','/screens.js','/forms.js','/ui.js','/styles.css','/mark.svg'):
            with self.subTest(path=path):
                self.assertEqual(self.request('GET',path)[0],200)
        self.assertEqual(json.loads(self.request('GET','/api/workspace')[1])['records'],[])
        request={'action':'project.save','data':{'name':'Synthetic HTTP project','color':'blue'},'token':'proof'}
        status,result=self.request('POST','/api/commands',request)
        self.assertEqual(status,200)
        self.assertEqual(json.loads(result)['id'],2)
        self.assertEqual(json.loads(self.request('GET','/api/workspace')[1])['projects'][1]['name'],'Synthetic HTTP project')
        self.assertEqual(self.request('POST','/api/commands',request)[0],200)
        self.assertEqual(len(json.loads(self.request('GET','/api/workspace')[1])['activity']),1)

    def test_boundaries_and_errors(self):
        self.assertEqual(self.request('GET','/../server.py')[0],404)
        self.assertEqual(self.request('GET','/.local/workspace.sqlite3')[0],404)
        self.assertEqual(self.request('GET','/api/workspace',headers={'Host':'invalid.example'})[0],403)
        self.assertEqual(self.request('POST','/api/commands',{},headers={'Origin':'https://invalid.example'})[0],403)
        self.assertEqual(self.request('POST','/api/commands',{},headers={'Content-Type':'text/plain'})[0],415)
        self.assertEqual(self.request('POST','/api/commands',{'data':{}})[0],400)
