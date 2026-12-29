function createBoard() {
  const people = { Finch: 1, Cedar: 0.35, Lumen: 0.1 }
  const jobs = [
    ['Finch','Campaign','Introduce the book to one new reader',0.1,'Draft an original, opt-in book recommendation. Simulate a first paid chapter referral with a fictional reference. No real outreach or payments.'],
    ['Cedar','Design','Design a two-colour reading poster',0.04,'Describe your layout and supply accessible colour choices for a library noticeboard.'],
    ['Lumen','Writing','Review a Bengali chapter heading',0.015,'Suggest two natural translations of “A personal security routine” and explain your preference.']
  ].map(([owner,category,title,pay,brief],i)=>({id:i+1,owner,category,title,pay,brief,stage:'Open',applicants:[],ratings:{}}))
  return {people,jobs}
}

function change(board, actor, data) {
  function check(ok, reason='Action unavailable. Refresh the board.') {
    if (!ok) throw Error(reason)
  }
  function field(key, max) {
    const value=data[key]
    check(typeof value==='string' && value.trim() && value.length<=max,'Check the text fields.')
    return value.trim()
  }
  const {people,jobs}=board
  check(Object.hasOwn(people,actor))
  if(data.action==='post'){
    const pay=Number(data.pay)
    check(Number.isFinite(pay) && pay>=0.0001 && pay<=people[actor] && +pay.toFixed(4)===pay,'Check your demo balance and use up to four decimal places.')
    const title=field('title',90), brief=field('brief',800), category=field('category',24)
    jobs.unshift({id:jobs.length+1,owner:actor,title,brief,pay,category,stage:'Open',applicants:[],ratings:{}})
    return
  }
  const job=jobs.find(j=>j.id===data.id)
  check(job)
  const owner=actor===job.owner, worker=actor===job.worker
  switch(data.action){
    case 'apply':
      check(!owner && job.stage==='Open' && !job.applicants.includes(actor))
      job.applicants.push(actor)
      break
    case 'hire':
      check(owner && job.stage==='Open' && job.applicants.includes(data.worker))
      job.worker=data.worker
      job.stage='In progress'
      break
    case 'submit':
      check(worker && job.stage==='In progress')
      job.work=field('work',1000)
      job.stage='In review'
      break
    case 'revise':
    case 'approve':
      check(owner && job.stage==='In review')
      job.stage=data.action==='approve'?'Approved':'In progress'
      break
    case 'pay':
      check(owner && job.stage==='Approved')
      check(people[actor]>=job.pay,'Insufficient simulated funds. No funds were reserved.')
      people[actor]=+(people[actor]-job.pay).toFixed(12)
      people[job.worker]=+(people[job.worker]+job.pay).toFixed(12)
      job.stage='Paid'
      break
    case 'rate':
      check((owner || worker) && job.stage==='Paid' && !Object.hasOwn(job.ratings,actor))
      const score=Number(data.score)
      check(Number.isInteger(score) && score>=1 && score<=5)
      job.ratings[actor]={score,review:field('review',240)}
      break
    default: throw Error('Unknown action.')
  }
}

function view(board, actor) {
  return {actor,balance:board.people[actor],names:Object.keys(board.people),
    jobs:board.jobs.map(({work,applicants,...job})=>({
      ...job,work:[job.owner,job.worker].includes(actor)?work:undefined,
      applicants:job.owner===actor?applicants:applicants.filter(name=>name===actor)
    }))}
}
if(typeof module!=='undefined') module.exports={createBoard,change,view}
