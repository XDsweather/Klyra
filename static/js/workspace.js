const {getLang,formatUZSCompact} = window.KlyraI18n;
const {showToast,escapeHtml:esc} = window.KlyraShell;
const tr=(u,r)=>getLang()==="ru"?r:u;
const q=s=>document.querySelector(s);
export async function post(path, body={}){
  const result=await fetch("/api/"+path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  const data=await result.json();
  if(!result.ok)throw Error(data.detail || tr("Amal bajarilmadi.","Действие недоступно."));
  return data;
}
function button(text,action,cls="btn btn-sm"){
  const el=document.createElement("button");
  el.className=cls;
  el.type="button";
  el.textContent=text;
  el.onclick=async()=>{
    el.disabled=true;
    try{await action()}catch(e){showToast(e.message,"danger")}finally{el.disabled=false}
  };
  return el;
}
function ask(text){
  const fab=q("#klyra-chat-fab");
  if(fab.getAttribute("aria-expanded")!=="true")fab.click();
  const input=q("#chat-input");
  input.value=text;
  if(!q("#chat-send-btn").disabled)q("#chat-form").requestSubmit();
}
function tutorial(start,owner){
  const steps=[
    ["#klyra-chat-fab",tr("Bosh agent","Главный агент"),
      owner?tr("Savol bering. Klyra uni agentlarga ajratadi va tekshirilgan javobni jamlaydi.","Задайте вопрос. Klyra распределит задачи и соберёт ответ."):
      tr("Klyra ish yordamchingiz. Mahsulot narxi va mavjudligi haqida soʻrashingiz mumkin.","Klyra помогает в работе. Спросите о ценах и наличии.")],
    ['.nav-link[href*="agents.html"]',tr("Agentlar","Агенты"),tr("Bu yerda har bir vazifa, model va javob bergan kompyuterni koʻrasiz.","Здесь видны задачи, модели и компьютеры, которые ответили.")],
    ['.nav-link[href*="archive.html"]',tr("Arxiv","Архив"),tr("Sizga ruxsat berilgan hujjatlardan javob va manbani toping.","Ищите ответы и источники в доступных документах.")],
    ["#approvals-heading",tr("Tasdiqlar","Согласования"),tr("Post qoralamasini tekshiring. Tasdiqlangan matn ham ijtimoiy tarmoqqa avtomatik chiqmaydi.","Проверьте черновик. Даже одобренные посты не публикуются автоматически.")],
    ["#report-button",tr("Hisobot","Отчёт"),tr("Bugungi savdo va agentlar ishini bitta hisobotda oching.","Посмотрите продажи и работу агентов за сегодня.")]
  ];
  if(!owner)steps.splice(3);
  document.querySelector("#tour")?.remove();
  const card=document.createElement("aside");
  card.id="tour";
  card.setAttribute("role","dialog");
  document.body.append(card);
  let active;
  function draw(i){
    active?.classList.remove("guided");
    q(".sidebar")?.classList.remove("is-open");
    if(i>=steps.length){card.remove();return}
    const [target,title,detail]=steps[i];
    active=q(target);
    if(active?.closest(".sidebar") && innerWidth<1000)q(".sidebar").classList.add("is-open");
    active?.classList.add("guided");
    active?.scrollIntoView({block:"center",behavior:"instant"});
    card.innerHTML="<small>"+(i+1)+" / "+steps.length+" · "+(owner?tr("Egasi","Владелец"):tr("Xodim","Сотрудник"))+
      "</small><h3>"+title+"</h3><p>"+detail+"</p>";
    const go=async n=>{await post("tutorial",{step:n>=steps.length?5:n});draw(n)};
    card.append(button(tr("Yopish","Закрыть"),()=>go(5),"btn btn-sm btn-ghost"));
    if(i)card.append(button(tr("Ortga","Назад"),()=>go(i-1)));
    const next=button(i+1===steps.length?tr("Tugatish","Готово"):tr("Keyingi","Далее"),()=>go(i+1),"btn btn-sm btn-primary");
    card.append(next);
    card.classList.toggle("is-side", !!active?.closest(".sidebar"));
    card.classList.toggle("is-top",!!active && active.getBoundingClientRect().top>innerHeight/2 && !active.closest(".sidebar"));
    next.focus({preventScroll:true});
    card.onkeydown=e=>{if(e.key==="Escape")go(5)};
  }
  draw(start);
}
function demoPanel(active){
  const summary=active.summary;
  const row=document.createElement("section");
  row.className="demo-overview";
  const record=active.slug==="libosxona"?tr("chek","чеков"):tr("faktura","счетов");
  row.innerHTML="<div><strong>"+esc(active.name)+" · DEMO</strong><small>"+esc(summary.start)+" — "+esc(summary.finish)+"</small></div>"+
    "<div><strong>"+summary.products+"</strong><small>"+tr("Mahsulotlar","Товары")+"</small></div>"+
    "<div><strong>"+Number(summary.n).toLocaleString("ru-RU")+" "+record+"</strong><small>"+esc(formatUZSCompact(summary.total))+"</small></div>";
  const prompt={
    demoplast:["Suv Tarmoq 500 m quvur soʻradi, 45 kunga nasiyaga beraylikmi?",tr("Suv Tarmoq qarzini tekshirish","Проверить долг Suv Tarmoq")],
    zarnur:["BQT 1 500 kub gazoblok va 20 t profil soʻrayapti. 60 kunga beraylikmi?",tr("BQT buyurtmasini tekshirish","Проверить заказ BQT")],
    libosxona:["Qora Arktika kurtka L qaysi filialda bor?",tr("Kurtka qoldigʻini topish","Найти куртку")]
  }[active.slug];
  row.append(button(prompt[1]+" ↗",()=>ask(prompt[0]),"btn btn-sm scenario"));
  q(".page-header").after(row);
  return prompt;
}
export async function init(page){
  const response=await fetch("/api/me");
  if(response.status===401){location.replace("/#login");return}
  if(!response.ok)throw Error("Klyra · "+response.status);
  const me=window.workspace=await response.json();
  const owner=me.role==="owner";
  const active=me.businesses.find(b=>b.id===me.business_id);
  me.active=active;
  if(!active && me.registered && page!=="onboarding"){location.replace("/onboarding.html?live");return}
  if(page==="onboarding" && !me.registered && !me.admin){location.replace("/#signup");return}
  if(active){
    const pick=document.createElement("select");
    pick.className="biz-pick";
    pick.setAttribute("aria-label",tr("Biznesni tanlash","Выбрать бизнес"));
    me.businesses.forEach(b=>pick.add(new Option(b.name+(b.slug?" · DEMO":""),b.id,false,b.id===active.id)));
    pick.onchange=async()=>{
      pick.disabled=true;
      try{await post("businesses/select",{id:Number(pick.value)});location.href="/index.html?live"}
      catch(e){showToast(e.message,"danger");pick.value=active.id;pick.disabled=false}
    };
    q("#hdr-biz-name").hidden=true;
    q(".biz-heading").prepend(pick);
  }
  if(active?.slug && page!=="onboarding"){
    const banner=document.createElement("div");
    banner.className="demo-strip";
    banner.textContent=tr("Demo maʼlumotlar","Демонстрационные данные");
    const action=document.createElement("a");
    action.href=me.registered?"/onboarding.html?live":"/#signup";
    action.textContent=tr("Oʻz biznesingizni qoʻshish","Добавить свой бизнес")+" ↗";
    banner.append(action);
    q("#app-topbar").after(banner);
  }
  if(!me.admin){
    q('.nav-link[href*="settings.html"]')?.setAttribute("hidden","");
    if(page==="settings"){location.replace("/index.html?live");return}
  }
  if(!owner || active?.slug){
    const upload=q("#archive-upload-form");
    if(upload){
      upload.hidden=true;
      const note=document.createElement("p");
      note.textContent=active?.slug?tr("Demo arxivi tayyor. Shaxsiy fayllar uchun oʻz biznesingizni qoʻshing.","Архив демо готов. Добавьте свой бизнес для личных файлов."):tr("Fayllarni faqat egasi yuklaydi.","Файлы загружает владелец.");
      upload.after(note);
    }
  }
  if(!owner){
    q("#approvals-heading")?.closest(".panel")?.setAttribute("hidden","");
    if(q("#ask-role")){q("#ask-role").value="staff";q("#ask-role").disabled=true}
  }
  if(page==="dashboard"){
    const bar=q(".page-header");
    if(owner){
      if(!active?.slug && me.registered){
        bar.append(button(tr("Xodim qoʻshish","Добавить сотрудника"),async()=>{
          const login=prompt(tr("Xodimning roʻyxatdan oʻtgan emaili yoki telefoni","Телефон или почта зарегистрированного сотрудника"));
          if(login){await post("members",{login});showToast(tr("Xodim qoʻshildi","Сотрудник добавлен"),"ok")}
        }));
      }
      const report=button(tr("Hisobot","Отчёт"),()=>ask("/report"));
      report.id="report-button";bar.append(report);
    }
    if(active?.slug)me.prompt=demoPanel(active);
    if(me.tutorial<5)setTimeout(()=>tutorial(me.tutorial,owner),200);
  }
  const help=button("?",async()=>{
    await post("tutorial",{step:0});
    if(page!=="dashboard")location.href="/index.html?live";
    else tutorial(0,owner);
  });
  help.title=tr("Yoʻriqnoma","Обучение");
  q(".topbar-right").append(help);
  window.addEventListener("klyra:lang-changed",()=>location.reload());
}
