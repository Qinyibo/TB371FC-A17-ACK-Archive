import concurrent.futures,http.server,os,pathlib,re,subprocess,threading,urllib.parse
D=pathlib.Path('D:/capture/TB371FC-JELLY-20261206-OFFLINE')
OLD=pathlib.Path('D:/capture/test-281-native-fast-persistent/dot-usb-r2-live/jelly-link-fix')
ROOT={'google':'https://dl.google.com/dl/android/maven2','central':'https://repo.maven.apache.org/maven2','plugins':'https://plugins.gradle.org/m2'}
cache=D/'maven-cache'
class Server(http.server.ThreadingHTTPServer):
    daemon_threads=True
class Handler(http.server.BaseHTTPRequestHandler):
    def do_HEAD(self): self.handle_request(False)
    def do_GET(self): self.handle_request(True)
    def log_message(self,*args): pass
    def handle_request(self, body):
        rel=urllib.parse.urlsplit(self.path).path.lstrip('/')
        key,_,name=rel.partition('/')
        if key not in ROOT or not re.fullmatch(r'[\w./+%-]+',name) or '%' in name or any(x in {'','..','.'} for x in name.split('/')):
            self.send_error(404); return
        dest=cache/key/name
        if not dest.is_file():
            dest.parent.mkdir(parents=True,exist_ok=True)
            temp=dest.with_name(dest.name+'.tmp-'+str(threading.get_ident()))
            p=subprocess.run(['curl.exe','--noproxy','*','-fsSL','--connect-timeout','6','--max-time','240','-o',str(temp),'-w','%{http_code}',ROOT[key]+'/'+name],capture_output=True)
            if p.returncode:
                temp.unlink(missing_ok=True)
                self.send_error(404 if p.stdout in (b'404',b'403') else 502); return
            temp.replace(dest)
        self.send_response(200); self.send_header('Content-Length',str(dest.stat().st_size)); self.end_headers()
        if body:
            try:
                with dest.open('rb') as f:
                    while chunk:=f.read(131072): self.wfile.write(chunk)
            except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError): pass
srv=Server(('127.0.0.1',57244),Handler); threading.Thread(target=srv.serve_forever,daemon=True).start()
port=srv.server_port
init=D/'local-official-maven.init.gradle'
prefix=f'http://127.0.0.1:{port}'
init.write_text('''
def configure = { repos, plugin ->
    repos.clear()
    repos.maven { url "PREFIX/google"; allowInsecureProtocol = true; content { includeGroupByRegex("com[.]android.*"); includeGroupByRegex("com[.]google.*"); includeGroupByRegex("androidx.*") } }
    repos.maven { url "PREFIX/central"; allowInsecureProtocol = true }
    if (plugin) repos.maven { url "PREFIX/plugins"; allowInsecureProtocol = true }
}
beforeSettings { configure(it.pluginManagement.repositories, true) }
settingsEvaluated { configure(it.pluginManagement.repositories, true); configure(it.dependencyResolutionManagement.repositories, false) }
'''.replace('PREFIX',prefix),encoding='utf-8')
env=os.environ.copy()
for k in ('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY'):env.pop(k,None)
env.update(ANDROID_HOME=str(OLD/'sdk'),ANDROID_USER_HOME=str(D/'android-user'),GRADLE_USER_HOME=str(D/'gradle-home'))
gradle=OLD/'gradle-dist/gradle-9.1.0/bin/gradle.bat'
with (D/'assemble-relay.log').open('wb') as log:
    r=subprocess.run([str(gradle),'-I',str(init),'--no-daemon','--console=plain','-Dorg.gradle.internal.http.socketTimeout=270000','-Dorg.gradle.internal.http.connectionTimeout=25000','--max-workers=6','-Pandroid.aapt2FromMavenOverride='+str(OLD/'sdk/build-tools/36.0.0/aapt2.exe'),':app:assembleDebug'],shell=True,cwd=D/'jelly',env=env,stdout=log,stderr=log)
srv.shutdown()
raise SystemExit(r.returncode)



