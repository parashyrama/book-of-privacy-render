const http=require('node:http')
const fs=require('node:fs')
const path=require('node:path')
const {randomBytes}=require('node:crypto')
const {createBoard,change,view}=require('./board')
const port=Number(process.env.PORT || 8749)
const local=!process.env.RENDER && !process.env.SHARED
const dir=process.env.DATA_DIR || path.join(__dirname,'.data')
fs.mkdirSync(dir,{recursive:true})
const file=path.join(dir,local?'preview.json':'pilot.json')
const initialBoard=local?createBoard():{people:{},jobs:[]}
let state=fs.existsSync(file)?JSON.parse(fs.readFileSync(file,'utf8')):{board:initialBoard,sessions:{}}
function save(next){
  fs.writeFileSync(file+'.tmp',JSON.stringify(next),{mode:0o600})
  fs.renameSync(file+'.tmp',file)
  state=next
}
const assets={'/':'index.html','/index.html':'index.html','/style.css':'style.css','/board.js':'board.js','/app.js':'app.js'}
const server=http.createServer(async(req,res)=>{
  function reply(status,value){
    res.writeHead(status,{'Content-Type':'application/json','Cache-Control':'no-store'})
    res.end(JSON.stringify(value))
  }
  try{
    const url=req.url
    if(Object.hasOwn(assets,url) && req.method==='GET'){
      const name=assets[url]
      const type=name.endsWith('.css')?'text/css':name.endsWith('.js')?'text/javascript':'text/html'
      let body=fs.readFileSync(path.join(__dirname,name),'utf8')
      if(name==='index.html') body=body.replace('data-mode="static"',local?'data-mode="local"':'data-mode="shared"')
      res.writeHead(200,{'Content-Type':type+'; charset=utf-8','Content-Security-Policy':"default-src 'self'; frame-ancestors 'none'; base-uri 'none'"})
      return res.end(body)
    }
    if(url!=='/api' || req.method!=='POST' || req.headers['content-type']!=='application/json') return reply(404,{error:'Unavailable'})
    let body=''
    req.setEncoding('utf8')
    for await(const chunk of req){
      body+=chunk
      if(body.length>8192) return reply(413,{error:'Too large'})
    }
    const data=JSON.parse(body)
    let actor=local?data.actor:null
    if(!local){
      const key=req.headers.cookie?.match(/(?:^|; )jobs=([a-f0-9]{64})(?:;|$)/)?.[1]
      actor=state.sessions[key]
      if(!actor){
        if(data.action!=='read') return reply(401,{error:'Reload to create a new pilot profile.'})
        const next=structuredClone(state)
        const token=randomBytes(32).toString('hex')
        actor='Pine-'+randomBytes(6).toString('hex')
        next.sessions[token]=actor
        next.board.people[actor]=1
        save(next)
        res.setHeader('Set-Cookie','jobs='+token+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=2592000'+(process.env.RENDER?'; Secure':''))
      }
    }
    if(!Object.hasOwn(state.board.people,actor)) return reply(400,{error:'Unknown account'})
    if(data.action!=='read'){
      const next=structuredClone(state)
      change(next.board,actor,data)
      save(next)
    }
    reply(200,view(state.board,actor))
  }catch(err){reply(400,{error:err.code?'Could not save the pilot board.':err.message})}
})
server.listen(port,local?'127.0.0.1':'0.0.0.0',()=>{
  console.log('Anonymous Jobs pilot on port '+server.address().port)
  if(local && process.argv.includes('--open')) require('node:child_process').execFile('cmd.exe',['/c','start','','http://127.0.0.1:'+port+'/'])
})
