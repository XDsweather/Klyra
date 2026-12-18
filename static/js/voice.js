import {phonemize,splitSentences} from "../vendor/uz-frontend.mjs";
const wake=/^\s*(?:hey[ ,]+|ey[ ,]+|salom[ ,]+)?(?:k[li]+[iyoea]*r+a|k[ei]l[iaey]*ra|kl[ei]y?ra|klara|kira|qilira|kilera|klir[ao]|cl[yia]ra|kelira|kiyra|kir[aо])\b[,. !?:-]*/i;
export function attach({form,input,submit,append}){
  const button=document.createElement("button");
  button.type="button";button.className="btn btn-sm";
  button.textContent="Ovoz";button.title="Ovozni yoqing va «Klyra, salom» deb ayting";
  form.prepend(button);
  const status=document.createElement("small");
  status.className="voice-status";status.hidden=true;form.before(status);
  let context,stream,node,source,player,active=false,busy=false,waitingUntil=0,generation=0;
  function statusText(text){status.textContent=text;status.hidden=!text}
  function stop(){
    active=false;generation++;node?.disconnect();source?.disconnect();player?.stop();
    stream?.getTracks().forEach(t=>t.stop());context?.close().catch(()=>{});context=null;
    button.textContent="Ovoz";button.setAttribute("aria-pressed","false");statusText("");busy=false;
  }
  async function say(text,gen){
    const normalized=text.replace(/\[[^\]]*\]/g,"").replace(/\bKlyra\b/gi,"Klira")
      .replace(/\bQQS\b/g,"qoʻshilgan qiymat soligʻi").replace(/(\d) m\b/g,"$1 metr")
      .replace(/(\d) (?=\d{3}\b)/g,"$1").replace(/(\d) (?=\d{3}\b)/g,"$1").replace(/(\d) (?=\d{3}\b)/g,"$1")
      .replace(/·/g,", ").replace(/\bm³/g,"kub metr");
    for(const sentence of splitSentences(normalized.slice(0,900))){
      if(!active || gen!==generation)return;
      if(!/[a-z0-9]/i.test(sentence))continue;
      const {ids,stress}=phonemize(sentence.slice(0,420));
      const res=await fetch("/api/tts",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({ids,stress})});
      if(!res.ok)throw Error("Ovozni yaratib boʻlmadi.");
      const sound=await context.decodeAudioData(await res.arrayBuffer());
      if(!active || gen!==generation)return;
      player=context.createBufferSource();player.buffer=sound;player.connect(context.destination);
      await new Promise(resolve=>{player.onended=resolve;player.start()});
      player=null;
    }
  }
  async function heard(buffer,gen){
    busy=true;
    try{
      statusText("Tinglayapman…");
      const res=await fetch("/api/stt",{method:"POST",headers:{"Content-Type":"application/octet-stream"},body:buffer});
      if(!res.ok)throw Error("Ovozni tanib boʻlmadi.");
      const {text}=await res.json();
      if(!active||gen!==generation)return;
      if(!text||(!wake.test(text)&&Date.now()>waitingUntil)){
        statusText("«Klyra» deb chaqiring. "+(text?"Eshitdim — "+text:""));return;
      }
      const command=text.replace(wake,"").trim()||"Salom";
      statusText("Siz aytdingiz — "+text);
      const answer=await submit(command);
      if(!answer || !active || gen!==generation)return;
      await say(answer,gen);
      waitingUntil=Date.now()+12000;
      statusText("Davom eting yoki «Klyra» deb chaqiring.");
    }catch(e){if(active)statusText(e.message)}
    finally{if(gen===generation)busy=false}
  }
  button.onclick=async()=>{
    if(active)return stop();
    button.disabled=true;
    try{
      context=new AudioContext({sampleRate:16000});
      await context.resume();
      stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true},video:false});
      active=true;const gen=++generation;
      source=context.createMediaStreamSource(stream);
      node=context.createScriptProcessor(2048,1,1);
      let chunks=[],silent=0,started=false;
      node.onaudioprocess=event=>{
        if(busy||!active||gen!==generation||input.disabled)return;
        const samples=event.inputBuffer.getChannelData(0);
        const rms=Math.sqrt(samples.reduce((n,x)=>n+x*x,0)/samples.length);
        chunks.push(Int16Array.from(samples,x=>Math.min(1,Math.max(-1,x))*32767));
        if(rms>0.012){started=true;silent=0}else silent++;
        if(!started&&chunks.length>3)chunks.shift();
        if(started&&(silent>5||chunks.length>=145)){
          const pcm=new Int16Array(chunks.length*2048);
          chunks.forEach((a,i)=>pcm.set(a,i*2048));chunks=[];started=false;silent=0;
          heard(pcm.buffer,gen);
        }
      };
      source.connect(node);node.connect(context.destination);
      button.textContent="Toʻxtatish";button.setAttribute("aria-pressed","true");
      statusText("Mikrofon yoqildi. «Klyra, salom» deb ayting.");
    }catch(e){stop();append("Mikrofonni yoqib boʻlmadi. Brauzer ruxsatini tekshiring.","bot")}
    finally{button.disabled=false}
  };
  window.addEventListener("pagehide",stop);
  document.addEventListener("visibilitychange",()=>{if(document.hidden&&active)stop()});
  document.querySelector("#chat-close-btn").addEventListener("click",stop);
  document.querySelector("#klyra-chat-fab").addEventListener("click",()=>{if(document.querySelector("#klyra-chat-drawer").hidden)stop()});
}
