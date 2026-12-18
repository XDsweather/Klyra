const $=sel=>document.querySelector(sel), slides=[...document.querySelectorAll("#deck section")];
const info=window.PITCH_CONTENT, pad=n=>String(n).padStart(2,"0");
let current=0,startX,remaining=info.reduce((n,s)=>n+s[1],0),running=false,t0;
function render(index){
 current=Math.max(0,Math.min(index,slides.length-1));
 slides.forEach((slide,i)=>slide.hidden=i!==current);
 document.querySelectorAll("nav button").forEach((b,i)=>b.setAttribute("aria-current",String(i===current)));
 $("#prev").disabled=current===0;$("#next").disabled=current===slides.length-1;
 $("#section").textContent=info[current][0];
 $("#page").textContent=pad(current+1)+" / "+pad(slides.length);
 document.body.classList.toggle("dark",current===slides.length-1);
 window.scrollTo(0,0);
}
info.forEach(([label,seconds],i)=>{
 const b=document.createElement("button");b.title=label+" · "+seconds+" s";b.setAttribute("aria-label",label);
 b.onclick=()=>render(i);$("nav").append(b);
});
$("#prev").onclick=()=>render(current-1);$("#next").onclick=()=>render(current+1);
$("#full").onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}catch{}};
document.addEventListener("keydown",e=>{
 if(e.altKey||e.metaKey||e.ctrlKey)return;
 if(e.key==="ArrowLeft")render(current-1);
 if(e.key==="ArrowRight"||(e.key===" "&&e.target===document.body)){e.preventDefault();render(current+1)}
 if(e.key==="Home")render(0);if(e.key==="End")render(slides.length-1);
 if(e.key==="f"||e.key==="F")$("#full").click();
});
document.addEventListener("touchstart",e=>startX=e.touches[0].clientX,{passive:true});
document.addEventListener("touchend",e=>{const dx=e.changedTouches[0].clientX-startX;if(Math.abs(dx)>60)render(current+(dx<0?1:-1))});
function clock(){
 const v=running?Math.max(0,remaining-(performance.now()-t0)/1000):remaining;
 if(v===0){remaining=0;running=false}
 $("#time").textContent=(running?"Ⅱ ":"▷ ")+pad(Math.floor(Math.ceil(v)/60))+":"+pad(Math.ceil(v)%60);
 return v
}
$("#time").onclick=()=>{if(running){remaining=clock();running=false}else{remaining=remaining||300;t0=performance.now();running=true}clock()};
setInterval(clock,300);render(0);
