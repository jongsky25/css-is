const names = ['Garden turtle','Ambervault','Jadestream'];
const clamp = x => Math.max(0, Math.min(1,x));
const smooth = x => (x=clamp(x), x*x*(3-2*x));
const pi = Math.PI;
const paintings=[];
const ready=Promise.all(['amber','jade'].map(async (name,i)=>{
  const image=new Image();
  image.src=name+'-poses.webp';
  await image.decode();
  paintings[i+1]=image;
}));
function studyPose(t,kind=1){
  const ramp=(a,b)=>smooth((t-a)/(b-a));
  const restAngle=kind?pi/2:0;
  const angle=pi*(ramp(2.4,4.6)-ramp(8.6,10.55))+restAngle*(1-ramp(.35,1.7)+ramp(10.55,11.7));
  const activity=kind?ramp(.35,.9)*(1-ramp(11.2,11.8)):1;
  return {angle, stride:t*1.45,
    walk:activity*(1-ramp(4.6,5.1)+ramp(8.4,9)), reach:ramp(4.8,5.45)-ramp(5.6,5.95),
    tuck:ramp(5.8,6.48)-ramp(7.3,8.15), blink:Math.sin(pi*ramp(7.84,8.2)),
    travel:activity*(-3+6*ramp(0,2.4)-6*ramp(4,5)+6*ramp(10.6,12))};
}
const hideDuration=8;
function hideAndPeek(t){
  const ease=(a,b)=>smooth((t-a)/(b-a));
  const turn=ease(.4,1.4)-ease(2.2,2.85);
  const hide=ease(2.85,3.35)-ease(5.7,6.5);
  const peek=ease(4.45,4.8)-ease(5.05,5.32);
  const turnBack=ease(6.1,6.6)-ease(7.25,7.95);
  const walk=ease(.4,.9)-ease(2.25,2.8)+ease(6.2,6.65)-ease(7.45,7.95);
  return {angle:pi/2-.98*turn+.98*turnBack,stride:t*1.9,walk,
    travel:0, lane:ease(.7,2.35)-ease(6.45,7.75),
    reach:peek*.6,tuck:hide*(1-.78*peek),hide,
    wiggle:Math.sin((t-3.6)*14)*(ease(3.55,3.8)-ease(4.06,4.36)),
    blink:0};
}
// Each cell contains a complete painted animal, including the shadow under the rim.
// Rows turn from profile to front. Columns retract from standing to shell-only.
const cellWidth=336,cellHeight=182;
const poseCanvas=document.createElement('canvas');
poseCanvas.width=cellWidth;
poseCanvas.height=cellHeight;
const poseContext=poseCanvas.getContext('2d');
const strideCanvas=document.createElement('canvas');
strideCanvas.width=cellWidth;
strideCanvas.height=cellHeight+12;
const strideContext=strideCanvas.getContext('2d');

function paintPose(kind,yaw,retraction){
  const row=clamp(yaw/(pi/2))*16,column=clamp(retraction)*8;
  const row0=Math.floor(row),col0=Math.floor(column);
  poseContext.clearRect(0,0,cellWidth,cellHeight);
  poseContext.globalCompositeOperation='lighter';
  for(let dy=0;dy<=1;dy++)for(let dx=0;dx<=1;dx++){
    const weight=(dy?row-row0:1-row+row0)*(dx?column-col0:1-column+col0);
    if(weight<=0)continue;
    poseContext.globalAlpha=weight;
    poseContext.drawImage(paintings[kind],(col0+dx)*cellWidth,(row0+dy)*cellHeight,
      cellWidth,cellHeight,0,0,cellWidth,cellHeight);
  }
  poseContext.globalAlpha=1;
  poseContext.globalCompositeOperation='source-over';
}

const restingFrames=new WeakMap();
function drawCandidate(canvas,kind,p){
  const resting=p.angle===pi/2 && (p.gaze??p.angle)===p.angle &&
    !p.walk && !p.reach && !p.tuck && !p.travel && !p.blink && !p.hide && !p.wiggle;
  if(resting && restingFrames.get(canvas)===kind)return;
  if(resting)restingFrames.set(canvas,kind);else restingFrames.delete(canvas);

  const c=canvas.getContext('2d');
  const direction=Math.cos(p.angle)<0?-1:1;
  const angle=p.angle+.28*((p.gaze??p.angle)-p.angle);
  const yaw=Math.acos(Math.abs(Math.cos(angle))),front=Math.sin(yaw);
  const tuck=p.hide?p.hide*.38+p.tuck*.62:p.tuck;
  paintPose(kind,yaw,tuck);
  // The original side portrait supplies the eye and a sliver of the upper lid.
  // Fold the lid down on the peek beat, within the bounds of the painted eye.
  if(p.blink>.02 && tuck<.1 && yaw<.09){
    const jade=kind===2, x=(jade?102:101)*2.8,y=(jade?27:22)*2.8;
    poseContext.save();poseContext.beginPath();
    poseContext.ellipse(x,y,4.2,4.3,0,0,2*pi);poseContext.clip();
    poseContext.drawImage(poseCanvas,x-5,y-7,10,3,x-5,y-5,10,10*p.blink);
    poseContext.restore();
  }
  c.setTransform(canvas.width/120,0,0,canvas.height/140,0,0);
  c.clearRect(0,0,120,140);
  const walk=p.walk*(1-tuck),phase=2*pi*p.stride*(kind===2?.91:.73);
  const shift=p.travel,ground=119.75;
  c.fillStyle='rgba(58,64,42,.14)';c.beginPath();
  c.ellipse(60+shift,121,33-5*front,2,0,0,2*pi);c.fill();
  c.translate(60+shift,ground);c.scale(direction,1);
  c.rotate(.013*Math.sin(phase-.8)*walk+.075*(p.wiggle??0));c.translate(-60,-ground);
  // Deform one continuous painting. The upper leg stays joined to its shoulder
  // as each sole rises and plants. Neck extension shares the same mapping.
  const hip=109+tuck*7,neckStart=65-front*5;
  const sourceHip=(hip-56)*2.8;
  const bodyDrop=.65*(1-Math.cos(phase))*walk;
  const reach=p.reach*(1-tuck);
  const stretch=x=>x+reach*(1-front)*3*smooth((x-neckStart)/38);
  // Rasterize on integer boundaries before rotating the painted silhouette.
  // This keeps antialiasing on the outline rather than between adjacent strips.
  const scale=cellWidth/120;
  strideContext.clearRect(0,0,strideCanvas.width,strideCanvas.height);
  for(let i=0;i<cellWidth;i+=4){
    const width=Math.min(4,cellWidth-i);
    const x=i/scale,mid=(i+width/2)/scale;
    const left=Math.round(stretch(x)*scale);
    const right=Math.round(stretch((i+width)/scale)*scale);
    const headLift=reach*2.3*((1-front)*smooth((mid-neckStart)/28)+front*Math.exp(-((mid-60)**2)/96));
    const top=Math.round(6+(bodyDrop-headLift)*scale);
    const joint=Math.round(6+(hip+bodyDrop-56)*scale);
    const lift=walk*2.8*Math.max(0,Math.sin(phase+(mid-60)*.09));
    const bottom=Math.round(6+cellHeight-lift*scale);
    strideContext.drawImage(poseCanvas,i,0,width,sourceHip,left,top,right-left,joint-top);
    strideContext.drawImage(poseCanvas,i,sourceHip,width,cellHeight-sourceHip,left,joint,right-left,bottom-joint);
  }
  c.drawImage(strideCanvas,0,56-6/scale,120,strideCanvas.height/scale);
}
