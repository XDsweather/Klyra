const $ = s => document.querySelector(s);
const ru = localStorage.getItem("klyra_lang")==="ru";
const tr = (uz,rus) => ru ? rus : uz;
const copy = {login:"Войти",badge:"Локальный искусственный интеллект",title:"ИИ-сотрудник для вашего бизнеса",
lead:"Задайте вопрос на своём языке. Klyra сверит данные о продажах, складе и документах и покажет источники.",
begin:"Начать",demo:"Войти в демо",example:"Пример вопроса",offline:"Работает без интернета",
offline2:"В автономном режиме файлы и переписка остаются на вашем компьютере.",cost:"⅛ месячной зарплаты",
cost2:"Это ориентир проекта. Итоговый тариф определим после пилота.",files:"Ваши документы",
files2:"Находите данные в Excel, CSV, Word и PDF.",name:"Ваше имя",contact:"Телефон или почта",password:"Пароль"};
if(ru){
  document.documentElement.lang="ru";
  document.querySelectorAll("[data-copy]").forEach(el=>el.textContent=copy[el.dataset.copy]);
  $("#lang").textContent="UZ";
}
$("#lang").onclick=()=>{localStorage.setItem("klyra_lang",ru?"uz":"ru");location.reload()};
let register;
const form=$("#entry"), dialog=$("#account");
function openForm(signup){
  register=signup;
  form.reset();
  form.elements.name.parentElement.hidden=!signup;
  form.elements.name.required=signup;
  form.elements.password.minLength=signup?8:1;
  form.elements.password.autocomplete=signup?"new-password":"current-password";
  $("#hint").textContent=signup?tr("Kamida 8 belgi.","Минимум 8 символов."):"";
  $("#dialog-title").textContent=$("#submit").textContent=signup?tr("Roʻyxatdan oʻtish","Создать аккаунт"):copyLabel();
  $("#change").textContent=signup?copyLabel():tr("Yangi hisob yaratish","Создать аккаунт");
  $("#auth-error").textContent="";
  if(!dialog.open)dialog.showModal();
}
function copyLabel(){return tr("Kirish","Войти")}
$(".close").onclick=()=>dialog.close();
$("#signin").onclick=()=>openForm(false);
$("#signup").onclick=()=>openForm(true);
$("#change").onclick=()=>openForm(!register);
async function enter(url,body,button,err){
  button.disabled=true;
  try{
    const response=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    const result=await response.json();
    if(!response.ok)throw Error(result.detail || tr("Kirish maʼlumotlarini tekshiring.","Проверьте данные для входа."));
    location.href=url==="/api/signup"?"/onboarding.html?live":"/index.html?live";
  }catch(e){err.textContent=e.message;button.disabled=false}
}
form.onsubmit=e=>{e.preventDefault();enter(register?"/api/signup":"/api/login",Object.fromEntries(new FormData(form)),$("#submit"),$("#auth-error"))};
$("#demo").onclick=()=>enter("/api/demo/login",{},$("#demo"),$("#error"));
fetch("/api/start").then(r=>r.json()).then(r=>$("#demo").hidden=!r.demo).catch(()=>$("#error").textContent=tr("Server bilan aloqa yoʻq.","Сервер недоступен."));
if(location.hash==="#signup")openForm(true);
if(location.hash==="#login")openForm(false);
