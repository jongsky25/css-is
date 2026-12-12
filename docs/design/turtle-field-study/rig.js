const names = ['Garden turtle','Ambervault','Jadestream'];
const clamp = x => Math.max(0, Math.min(1,x));
const smooth = x => (x=clamp(x), x*x*(3-2*x));
const pi = Math.PI;
const profile = [{}, {w:78,h:58,leg:7,reach:40}, {w:86,h:41,leg:5.5,reach:45}];
const images = new Map();
const ready = Promise.all(['amber','jade','amber-front','jade-front'].map(async name=>{
  const im = new Image(); im.src=name+'.webp'; await im.decode(); images.set(name,im);
}));
function studyPose(t){
  const ramp=(a,b)=>smooth((t-a)/(b-a));
  return {angle:pi*(ramp(2.4,4.6)-ramp(8.6,11)), stride:t*1.45,
    walk:1-ramp(4.6,5.1)+ramp(8.4,9), reach:ramp(4.8,5.45)-ramp(5.6,5.95),
    tuck:ramp(5.8,6.48)-ramp(7.3,8.15), blink:Math.sin(pi*ramp(7.84,8.2)),
    travel:-3+6*ramp(0,2.4)-6*ramp(4,5)+6*ramp(10.6,12)};
}
function path(c,d,fill,stroke,width=.7){
  const p=new Path2D(d);
  if(fill){c.fillStyle=fill;c.fill(p)}
  if(stroke){c.strokeStyle=stroke;c.lineWidth=width;c.stroke(p)}
}
function oval(c,x,y,rx,ry,color){
  if(rx<=0||ry<=0)return;
  c.fillStyle=color;c.beginPath();c.ellipse(x,y,rx,ry,0,0,pi*2);c.fill();
}
function wash(c,x,y,r,stops){
  const g=c.createRadialGradient(x,y,0,x,y,r);
  stops.forEach(([at,col])=>g.addColorStop(at,col));return g;
}
function drawCandidate(canvas,kind,p){
  const c=canvas.getContext('2d'), spec=profile[kind], jade=kind===2;
  c.setTransform(canvas.width/120,0,0,canvas.height/140,0,0);
  c.clearRect(0,0,120,140);c.translate(0,-1);c.lineCap='round';c.lineJoin='round';
  const side=Math.cos(p.angle), front=Math.sin(p.angle), phase=2*pi*p.stride;
  const cx=58+p.travel, shellW=Math.hypot(spec.w*side,(jade?56:62)*front);
  const bodyY=110+(.95*Math.sin(phase-.9))*p.walk;
  const sway=1.35*Math.sin(phase-.8)*p.walk;
  const skin=jade?['#c6d99b','#85ac74','#456e59']:['#d9d999','#9ab66e','#526d48'];
  oval(c,cx,121,33-5*front,2.3,'rgba(67,74,51,.13)');
  // Project the four planted feet around the shell as the shoulders pivot.
  const feet=[];
  for(const fore of [-1,1]) for(const near of [-1,1]){
    const step=phase+(fore*near>0?pi:0)+(fore>0?.25:0);
    const z=near*side+fore*front;
    feet.push({z,x:cx+fore*spec.w*.29*side-near*18*front+Math.sin(step)*3.6*p.walk*side,
      y:118+z*.95-Math.max(0,Math.cos(step))*3.4*p.walk,shade:z<-.1});
  }
  function foot(f){
    c.save();c.translate(f.x,f.y);c.scale(spec.leg/7,1);
    path(c,'M-6 -17 Q-3 -19 5 -15 L5 -8 Q5 -5 8 -3 Q10 0 6 1 Q0 2 -6 1 Q-8 0 -7 -4 Z',
      f.shade?'#597451':wash(c,-3,-10,17,[[0,skin[0]],[.55,skin[1]],[1,skin[2]]]),skin[2]);
    for(const x of [-3,1,5])path(c,`M${x} 0 q0 -1.8 1 -2`,null,'#d7d6a6',.95);
    c.restore();
  }
  feet.sort((a,b)=>a.z-b.z).forEach(f=>{if(front<.6 || f.z>-.2)foot(f)});
  c.save();c.translate(cx+sway,bodyY);
  c.save();c.scale(side||.001,1);
  path(c,`M-26 -12 Q-35 -4 -${jade?48:44} -5 Q-41 1 -27 1Z`,skin[1],skin[2]);c.restore();
  const headX=side*(spec.reach+4*p.reach-26*p.tuck);
  const headY=-16+front*7+8*p.tuck-3*p.reach;
  function head(){
    c.save();c.translate(headX,headY);c.scale(1-.28*p.tuck,1-.38*p.tuck);
    const dir=side<0?-1:1, a=Math.abs(side);
    c.scale(dir,1);
    // Neck root continues into the shell even at maximum extension.
    path(c,`M${-28*a-4} 1 Q${-13-2*front} -1 ${-8-5*front} -5 Q${-5-3*front} -13 4 -12 Q13 -12 14 -4 Q17 4 10 8 Q4 12 -5 9 Q${-13-3*a} 9 ${-30*a-4} ${14-8*front}Z`,
      wash(c,0,-8,26,[[0,skin[0]],[.52,skin[1]],[1,skin[2]]]),skin[2],.75);
    oval(c,2,5,5,1.6,'rgba(239,205,150,.48)');
    for(const [x,y] of [[-6,-5],[-8,-2],[-5,-2],[-10,1]])oval(c,x,y,.8,.54,'#75976c');
    function eye(x,scale){
      c.save();c.translate(x,-3.8);c.scale(scale,Math.max(.08,1-p.blink));
      oval(c,0,0,2.8,3.1,'#5c7051');oval(c,0,-.1,2.4,2.6,'#fff2d5');
      oval(c,.6,-.15,1.8,2.2,'#3d4937');oval(c,1.05,-.95,.65,.7,'#fffcde');c.restore();
    }
    eye(6.7,1);if(front>.45)eye(-6,(front-.45)/.55);
    path(c,`M${3-6*front} 5 Q7 7 12 2.9`,null,'#4e644d',.82);
    oval(c,11,.6,.75,.55,skin[2]);c.restore();
  }
  if(front<.95)head();
  const key=jade?'jade':'amber';
  const y=-spec.h;
  c.save(); if(side<0)c.scale(-1,1);
  c.drawImage(images.get(key),-shellW/2,y,shellW,spec.h);
  c.globalAlpha=smooth(front);
  c.drawImage(images.get(key+'-front'),-shellW/2,y,shellW,spec.h);c.restore();
  // At chest-on angles the neck emerges through the opening in the rim.
  c.save();c.globalAlpha=smooth((front-.52)/.36)*(1-p.tuck);if(c.globalAlpha>.001)head();c.restore();
  c.restore();
}
