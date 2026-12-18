const $=s=>document.querySelector(s),branch=$("#branch"),modal=$("dialog"),option=$("#option"),qty=$("#qty");
const money=n=>n.toLocaleString("ru-RU")+" soʻm";
let products=[],category="Hammasi";
const icon=p=>{
 const kind=p.sku[0], art={
 J:"M13 5H35L41 43H28L24 20L20 43H7Z M13 10H35 M24 6V15",
 U:"M16 6H32L43 40H5Z M16 11H32 M21 14L17 39 M27 14L31 39",
 O:"M8 12L20 13L25 21L42 28L44 35H4V27Z M5 31H41 M26 22L23 25 M31 24L28 27",
 A:"M9 32V22A15 15 0 0 1 39 22V32 M7 32H41V40H7Z M24 7V32 M16 12V32 M32 12V32",
 D:"M17 5Q24 15 31 5L37 11L31 20L43 43H5L17 20L11 11Z M17 20H31"
 };
 return '<svg viewBox="0 0 48 48" height="62" fill="none" stroke="currentColor" stroke-width="1.45" stroke-linejoin="round"><path d="'+(art[kind]||"M16 6Q24 14 32 6L40 11L46 31L39 34L34 21V42H14V21L9 34L2 31L8 11Z M24 11V41 M16 33L21 29 M32 33L27 29")+'"/></svg>';
};
function openProduct(p){
 modal.querySelector("h2").textContent=p.nomi;
 $(".desc").textContent=p.material+" · "+money(p.price);
 const stock=p.options.filter(v=>v.branch===branch.value);
 option.replaceChildren(...stock.map((v,i)=>new Option(v.color+" / "+v.size+" · "+v.qty+" ta",i)));
 qty.value=1;$("#note").textContent="";
 function refresh(){
   qty.max=Math.min(stock[+option.value].qty,20);
   $(".total").textContent="Jami "+money(p.price*Number(qty.value));
   $(".buy").disabled=!qty.value||!qty.checkValidity();
 }
 option.onchange=()=>{qty.value=1;refresh()};qty.oninput=refresh;refresh();
 $(".buy").onclick=()=>{
   const data={id:stock[+option.value].id,branch:branch.value,qty:Number(qty.value)};
   if(window.Telegram?.WebApp?.initData||location.hash.includes("tgWebApp")){
     if(window.Telegram?.WebApp)return Telegram.WebApp.sendData(JSON.stringify(data));
   }
   $("#note").textContent="Demo tanlov tayyor. Buyurtma uchun Telegram botida /start ni bosib, doʻkonni oching.";
 };
 modal.showModal();
}
function display(){
 const root=$("#results");root.replaceChildren();
 for(const p of products){
   if(category!=="Hammasi"&&p.kategoriya!==category)continue;
   if(!p.nomi.toLowerCase().includes($("#search").value.trim().toLowerCase()))continue;
   const btn=document.createElement("button");
   btn.innerHTML='<div class="thumb">'+icon(p)+'</div>';
   const count=p.options.filter(v=>v.branch===branch.value).reduce((t,v)=>t+v.qty,0);
   btn.disabled=count===0;
   for(const [tag,value] of [["span",p.nomi],["b",money(p.price)],["small",count?count+" ta bor":"Tugagan"]]){
     const el=document.createElement(tag);el.textContent=value;btn.append(el);
   }
   btn.onclick=()=>openProduct(p);root.append(btn);
 }
 if(!root.children.length)root.textContent="Bu mahsulot topilmadi.";
}
(async()=>{
 if(location.hash.includes("tgWebApp")){
   const sdk=document.createElement("script");sdk.src="https://telegram.org/js/telegram-web-app.js";
   sdk.onload=()=>{Telegram.WebApp.ready();Telegram.WebApp.expand()};document.head.append(sdk);
 }
 products=await (await fetch("./catalog.json")).json();
 for(const name of ["Hammasi",...new Set(products.map(p=>p.kategoriya))]){
   const btn=document.createElement("button");btn.textContent=name;
   btn.className=category===name?"on":"";
   btn.onclick=()=>{category=name;$("nav .on").className="";btn.className="on";display()};
   $("nav").append(btn);
 }
 branch.onchange=display;$("#search").oninput=display;display();
})().catch(()=>$("#results").textContent="Katalog ochilmadi. Sahifani yangilang.");
