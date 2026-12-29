const $=id=>document.getElementById(id)
const mode=document.documentElement.dataset.mode
const dialog=document.querySelector('dialog')
const escapeText=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
let current
$('switch').hidden=mode==='shared'
$('switch').style.display=mode==='shared'?'none':'block'
$('mode').textContent=({static:'BROWSER DEMO',local:'LOCAL PREVIEW',shared:'SHARED PILOT'})[mode]
async function run(action='read',values={}){
  const actor=$('actor').value
  const data={...values,actor,action}
  $('status').textContent=''
  try{
    if(mode==='static'){
      const board=JSON.parse(localStorage.getItem('jobs-v1')) || createBoard()
      if(action!=='read') change(board,actor,data)
      localStorage.setItem('jobs-v1',JSON.stringify(board))
      current=view(board,actor)
    }else{
      const response=await fetch('./api',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
      const result=await response.json()
      if(!response.ok) throw Error(result.error)
      current=result
    }
    dialog.close()
    render()
  }catch(error){
    if(dialog.open) $('feedback').textContent=error.message
    else $('status').textContent=error.message
  }
}
function modal(content){
  $('panel').innerHTML=content+'<p id="feedback" role="alert"></p>'
  dialog.showModal()
}
function form(title,fields,label,action,id){
  modal('<h2>'+title+'</h2><form>'+fields+'<button class="primary">'+label+'</button></form>')
  dialog.querySelector('form').onsubmit=e=>{
    e.preventDefault()
    run(action,{...Object.fromEntries(new FormData(e.target)),id})
  }
}
function stats(name){
  const done=current.jobs.filter(j=>j.stage==='Paid' && [j.worker,j.owner].includes(name))
  const reviews=done.map(j=>j.ratings[j.owner===name?j.worker:j.owner]).filter(Boolean)
  const score=reviews.length?(reviews.reduce((s,r)=>s+r.score,0)/reviews.length).toFixed(1)+' ★':'Unrated'
  return {reviews,summary:score+' · '+done.length+' completed'}
}
function profile(name){
  const {reviews,summary}=stats(name)
  modal('<small>PUBLIC PROFILE</small><h2>'+escapeText(name)+'</h2><p>'+summary+'</p>'+
    (reviews.map(r=>'<p>'+r.score+' ★ · '+escapeText(r.review)+'</p>').join('')||'No reviews yet.'))
}
function card(j){
  const me=current.actor,owner=j.owner===me,worker=j.worker===me
  const person=name=>'<button class="person" data-profile="'+escapeText(name)+'">'+escapeText(name)+' · '+stats(name).summary+'</button>'
  const button=(action,label,name='')=>'<button data-action="'+action+'" data-id="'+j.id+'" data-worker="'+escapeText(name)+'">'+escapeText(label)+'</button>'
  let actions=''
  if(j.stage==='Open'){
    if(owner) actions=j.applicants.map(n=>person(n)+button('hire','Hire '+n,n)).join('')||'Waiting for applicants'
    else actions=j.applicants.includes(me)?'Applied':button('apply','Apply ↗')
  }
  if(worker && j.stage==='In progress') actions=button('submit','Submit work')
  if(owner && j.stage==='In review') actions=button('approve','Approve')+button('revise','Request revision')
  if(owner && j.stage==='Approved') actions=button('pay','Simulate direct payment')
  if((worker||owner) && j.stage==='Paid') actions=j.ratings[me]?'Review saved':button('rate','Leave a review')
  return '<article><div class="row"><small>'+escapeText(j.category.toUpperCase())+'</small><span class="tag">'+j.stage+
    '</span><span class="price">'+j.pay+' XMR · demo</span></div><h3>'+escapeText(j.title)+'</h3><p>'+escapeText(j.brief)+
    '</p><div class="row">Posted by '+person(j.owner)+(j.worker?' Assigned to '+person(j.worker):'')+'</div>'+
    (j.work?'<p><b>Submission</b> '+escapeText(j.work)+'</p>':'')+'<div class="row">'+actions+'</div></article>'
}
function render(){
  if(!current)return
  $('identity').textContent=current.actor
  $('funds').textContent=current.balance+' XMR · simulated wallet'
  const filter=$('filter').value,query=$('search').value.toLowerCase()
  const jobs=current.jobs.filter(j=>[j.title,j.category,j.brief,j.owner,j.worker].join(' ').toLowerCase().includes(query) &&
    (filter==='All jobs'||j.stage===filter||(filter==='My jobs' && [j.owner,j.worker,...j.applicants].includes(current.actor))))
  $('list').innerHTML=jobs.map(card).join('')||(current.jobs.length?'<p>No matches. Try another filter.</p>':'<p>Post the first test brief. Open a separate browser profile to apply as a worker.</p>')
}
$('list').onclick=e=>{
  const {profile:name,action,id,worker}=e.target.dataset
  if(name) return profile(name)
  if(!action)return
  if(action==='submit')return form('Submit work','<label>Fictional deliverable<textarea name="work" maxlength="1000" required></textarea></label>','Send for review',action,+id)
  if(action==='rate')return form('Rate this job','<label>Stars<select name="score"><option>5</option><option>4</option><option>3</option><option>2</option><option>1</option></select></label><label>Public review<textarea name="review" maxlength="240" required></textarea></label>','Save review',action,+id)
  run(action,{id:+id,worker})
}
$('post').onclick=()=>form('Post a job','<label>Title<input name="title" required maxlength="90"></label><label>Category<input name="category" maxlength="24" required></label><label>Brief<textarea name="brief" required maxlength="800"></textarea></label><label>Demo XMR<input name="pay" type="number" step="0.0001" min="0.0001" required></label><p>Balance checked at posting. Nothing is reserved.</p>','Post listing','post')
$('profile').onclick=()=>current && profile(current.actor)
$('refresh').onclick=()=>run()
$('actor').onchange=()=>run()
$('filter').onchange=$('search').oninput=render
$('close').onclick=()=>dialog.close()
run()
