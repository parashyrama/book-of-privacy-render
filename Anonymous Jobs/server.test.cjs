const {spawn}=require('node:child_process')
const {once}=require('node:events')
const {mkdtempSync}=require('node:fs')
const {tmpdir}=require('node:os')
const {join}=require('node:path')
const assert=require('node:assert/strict')
const test=require('node:test')

for(const shared of [false,true]) test(shared?'shared pilot isolates sessions and submissions':'local preview serves the three profiles',{timeout:15000},async t=>{
  const env={...process.env,RENDER:'',SHARED:shared?'1':'',PORT:'0',DATA_DIR:mkdtempSync(join(tmpdir(),'jobs-test-'))}
  const server=spawn(process.execPath,['server.js'],{env,windowsHide:true})
  t.after(()=>server.kill())
  const [line]=await once(server.stdout,'data')
  const root='http://127.0.0.1:'+String(line).trim().split(' ').pop()
  assert.ok((await (await fetch(root)).text()).includes(shared?'data-mode="shared"':'data-mode="local"'))
  assert.equal((await fetch(root+'/server.js')).status,404)
  function session(){
    let cookie=''
    return async (action='read',fields={},status=200)=>{
      const reply=await fetch(root+'/api',{method:'POST',headers:{cookie,'Content-Type':'application/json'},body:JSON.stringify({action,actor:'Finch',...fields})})
      cookie=reply.headers.get('set-cookie')?.split(';')[0]||cookie
      assert.equal(reply.status,status)
      return reply.json()
    }
  }
  const poster=session(),worker=session(),other=session()
  const first=await poster()
  if(!shared) return assert.equal(first.jobs.length,3)
  const second=await worker()
  assert.notEqual(first.actor,second.actor)
  await poster('post',{title:'Demo',brief:'Example',category:'Writing',pay:0.1})
  await worker('apply',{id:1})
  await worker('hire',{id:1,actor:first.actor,worker:second.actor},400)
  await poster('hire',{id:1,worker:second.actor})
  await worker('submit',{id:1,work:'Sample'})
  assert.equal((await other()).jobs[0].work,undefined)
  assert.equal((await poster()).jobs[0].work,'Sample')
  await poster('approve',{id:1})
  await poster('pay',{id:1})
  assert.equal((await worker()).balance,1.1)
})
