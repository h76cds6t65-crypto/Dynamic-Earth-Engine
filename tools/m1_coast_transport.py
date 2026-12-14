"""Equivalent one-request-per-line transport for pinned coast worker; no physical changes."""
import hashlib, json, os, select, subprocess, time
from src import m1_authority_coast as c
from src.m0 import canonical, Rejected

PIN='f4321bef61bc77790118cb49f7eb11f307c9196f'
LIMIT=64*1024*1024


def source():
    raw=c.WORKER.read_bytes()
    if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=PIN:raise Rejected('transport worker pin')
    pre,tail=raw.decode().split('const input=JSON.parse(fs.readFileSync(0,"utf8"));\n')
    compile='const factory=new Function(source+"\\nreturn configurableFactory;")();\n'
    output='process.stdout.write(JSON.stringify({result,propertyCalls:engine.ctx.calls()}));'
    assert tail.count(compile)==tail.count(output)==1
    tail=tail.replace(compile,'').replace(output,'return {result,propertyCalls:engine.ctx.calls()};')
    return pre+compile+'\nfunction execute(input){\n'+tail+'\n}\n'+'''const readline=require('node:readline');
const rl=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
rl.on('line',line=>{try{const value=execute(JSON.parse(line));process.stdout.write(JSON.stringify({ok:true,value})+'\\n')}catch(e){process.stdout.write(JSON.stringify({ok:false,error:e instanceof Error?e.message:'unknown'})+'\\n')}});
'''

class Transport:
    def __enter__(self):
        self.p=subprocess.Popen(['node','-e',source()],cwd=c.WORKER.parent,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,bufsize=0)
        self.buf=b'';self.calls=0;self.old=c.worker
        self.write=self.p.stdin.fileno();self.read=self.p.stdout.fileno();os.set_blocking(self.write,False);os.set_blocking(self.read,False)
        c.worker=self.worker;return self
    def close(self):
        if self.p.poll() is None:
            self.p.terminate()
            try:self.p.wait(timeout=2)
            except subprocess.TimeoutExpired:self.p.kill();self.p.wait()
        self.p.stdin.close();self.p.stdout.close()
    def __exit__(self,*exc):
        c.worker=self.old;self.close()
    def request(self,inp):
        data=canonical(inp).encode()+b'\n';deadline=time.monotonic()+20
        if len(data)>LIMIT:raise Rejected('transport request size')
        try:
            pos=0
            while pos<len(data):
                left=deadline-time.monotonic()
                if left<=0 or not select.select([],[self.write],[],left)[1]:raise TimeoutError('write')
                pos+=os.write(self.write,data[pos:])
            while b'\n' not in self.buf:
                left=deadline-time.monotonic()
                if left<=0 or not select.select([self.read],[],[],left)[0]:raise TimeoutError('read')
                piece=os.read(self.read,65536)
                if not piece:raise EOFError('worker closed')
                self.buf+=piece
                if len(self.buf)>LIMIT:raise ValueError('response size')
            line,self.buf=self.buf.split(b'\n',1);obj=json.loads(line);self.calls+=1
        except (OSError,ValueError,EOFError) as e:
            self.close();raise Rejected('transport unavailable') from e
        if obj.get('ok') is not True:
            if obj.get('error')=='CFL':raise Rejected('worker rejected: \nError: CFL\n')
            self.close();raise Rejected('worker rejected: '+str(obj.get('error'))[:200])
        return obj['value']
    def worker(self,s,dt,cached=True,inject=False):
        area=(1/s['factor'])**2;cells=[];chosen=set(s['sea'])
        for v in s['cells']:
            z,_=c.geom(v,area);cells.append(dict(h=v['water_ng']/(c.RHO*c.KG*area),q=v['q'],z=z,A=[[p,[m/c.KG]] for p,m in v['active']],B=[[p,[m/c.KG]] for p,m in v['substrate']],S=[v['susp_ng']/c.KG],p=v['pore_ng']/(c.RHO*c.KG),base=v['base_m'],target=v['target_ng']/c.KG))
        inp=dict(config=c.b.config()['material'],n=5*s['factor'],dx=1/s['factor'],initialPorosity=c.PHI[0],dt_ns=dt,epoch=s['epoch'],cached=cached,inject=inject,cells=cells,ocean=[v['id'] in chosen for v in s['cells']])
        return self.request(inp)
