const baseline=fetch('baseline.svg').then(r=>r.text());
async function mount(host,k){
  host.replaceChildren();
  if(k){const canvas=document.createElement('canvas');canvas.width=480;canvas.height=560;host.append(canvas);await ready;return p=>drawCandidate(canvas,k,p)}
  host.innerHTML=await baseline;
  const get=s=>host.querySelector(s),body=get('.av-body'),head=get('.av-turtle-head'),lid=get('.av-lid');
  const feet=[get('.av-foot-l'),get('.av-foot-r')];
  return p=>{
    const cycle=p.stride*2*pi, face=Math.cos(p.angle)>=0?1:-1;
    get('#baseline').setAttribute('transform',`translate(${60+p.travel} 0) scale(${face} 1) translate(-60 0)`);
    body.setAttribute('transform',`translate(60 109) rotate(${-1.3*Math.cos(cycle/2)*p.walk}) scale(${1+.04*p.reach} ${1-.07*p.reach}) translate(-60 -109)`);
    head.setAttribute('transform',`translate(${93-26*p.tuck+2*p.reach} ${103+7*p.tuck}) scale(${1-.45*p.tuck}) translate(-93 -103)`);
    lid.style.display=p.blink>.6?'inline':'none';
    feet.forEach((f,i)=>{const step=(p.stride+i*.5)%1;
      const x=(step<.5?-4+16*step:4-16*(step-.5))*p.walk;
      const y=-4*Math.max(0,1-Math.abs(step-.75)*4)*p.walk;
      f.setAttribute('transform',`translate(${x} ${y}) rotate(${x*3} ${i?79:35} 104)`);});
  };
}
const rest=(kind=1)=>({angle:kind?pi/2:0,reach:0,tuck:0,blink:0,travel:0,walk:0,stride:0});
async function phone(){
  const arena=document.querySelector('.arena'),choices=document.querySelector('.choices');
  if(!arena)return;
  let selected=1,draw=()=>{},angle=0,target=0,extension=0,touchStart=null,playing=null,previous=0,token=0;
  let clip=studyPose,duration=12,lane=0;
  const peekButton=document.querySelector("#peek");
  const scrub=document.querySelector('#scrub'),time=document.querySelector('#time');
  let recenterAt=Infinity,paused=null, lastPose=rest(), gaze=0;
  function showTime(t){scrub.value=t;time.value=t.toFixed(1)+' s'}
  scrub.oninput=()=>{playing=null;paused=Number(scrub.value);showTime(paused)};
  async function select(k){
    lane=0;peekButton.hidden=!k;clip=studyPose;duration=12;scrub.max=duration;
    const version=++token;selected=k;playing=paused=null;lastPose=rest(k);gaze=angle=target=lastPose.angle;extension=0;recenterAt=Infinity;showTime(0);touchStart=null;
    [...choices.children].forEach((b,i)=>b.setAttribute('aria-pressed',String(i===k)));
    document.querySelector('#name').textContent=names[k];document.querySelector('#points').textContent=k?'700 points · Proposed form':'400 points · Current stage six';
    const renderer=await mount(arena,k);if(version===token){draw=renderer;draw(lastPose)}
  }
  names.forEach((n,i)=>{const b=document.createElement('button');b.textContent=n;b.onclick=()=>select(i);choices.append(b)});
  function engage(left){lane=lastPose.lane??0;recenterAt=Infinity;angle=lastPose.angle;gaze=lastPose.gaze??angle;playing=paused=null;target=left?pi:0;touchStart=performance.now()}
  function side(e){return e.clientX<arena.getBoundingClientRect().left+arena.clientWidth/2}
  arena.onpointerdown=e=>{arena.setPointerCapture(e.pointerId);engage(side(e))};
  arena.onpointermove=e=>{if(touchStart!==null)target=side(e)?pi:0};
  function release(){
    if(touchStart===null)return;
    const now=performance.now();
    if(selected)recenterAt=now+(now-touchStart>230?120:950);
    touchStart=null;
  }
  arena.onpointerup=arena.onpointercancel=arena.onlostpointercapture=release;
  arena.oncontextmenu=e=>e.preventDefault();
  arena.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();if(!e.repeat)engage(e.key==='ArrowLeft')}};
  arena.onkeyup=arena.onblur=release;
  function play(animation,seconds){clip=animation;duration=seconds;scrub.max=seconds;paused=null;playing=performance.now();gaze=angle=target=rest(selected).angle;extension=0;recenterAt=Infinity;touchStart=null}
  peekButton.onclick=()=>play(hideAndPeek,hideDuration);
  document.querySelector('#replay').onclick=()=>play(studyPose,12);
  function tick(now){
    const dt=Math.min(.05,(now-previous)/1000);previous=now;
    let p=rest(selected);
    if(playing!==null){const t=(now-playing)/1000;if(t<=duration){p=clip(t,selected);showTime(t)}else{playing=null;showTime(0)}}
    else if(paused!==null)p=clip(paused,selected);
    else{
      if(now>=recenterAt){target=rest(selected).angle;recenterAt=Infinity}
      gaze+=Math.sign(target-gaze)*Math.min(Math.abs(target-gaze),dt*3.25);
      const moving=Math.abs(target-angle);angle+=Math.sign(target-angle)*Math.min(moving,dt*2.25);
      extension+=((touchStart!==null&&now-touchStart>230?1:0)-extension)*(1-Math.exp(-dt*6));
      lane*=Math.exp(-dt*4);
      Object.assign(p,{angle,lane,gaze:angle+Math.max(-.32,Math.min(.32,gaze-angle)),reach:extension,travel:-3*Math.cos(angle)*extension,walk:Math.min(1,moving*3),stride:now/730});
    }
    lastPose=p;draw(p);
    if(arena.firstElementChild)arena.firstElementChild.style.transform=p.lane?`translateX(${p.lane*Math.min(70,arena.clientWidth*.16)}px)`:'';
    requestAnimationFrame(tick);
  }
  await select(selected);
  if(!matchMedia('(prefers-reduced-motion: reduce)').matches)play(hideAndPeek,hideDuration);
  requestAnimationFrame(tick);
}
phone();
