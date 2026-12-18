
const progress=document.querySelector('.reading-progress');
const topButton=document.querySelector('.back-top');
const updateScroll=()=>{
  const max=document.documentElement.scrollHeight-innerHeight;
  if(progress) progress.style.width=(max>0?scrollY/max*100:0)+'%';
  if(topButton) topButton.classList.toggle('visible',scrollY>700);
};
addEventListener('scroll',updateScroll,{passive:true});
updateScroll();
if(topButton) topButton.addEventListener('click',()=>scrollTo({top:0,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'}));
const LEAD_ENDPOINTS=[
  'https://wb.snezhko.ru/webhook/lead-form'
];
// performance.now() measures time since navigation, including time before autofill.
const form_loaded_at = Math.floor(performance.timeOrigin);
function looksRandom(value) {
  const word = value.trim();
  return /^[A-Za-z]{12,}$/.test(word) &&
    (word.match(/[a-z](?=[A-Z])|[A-Z](?=[a-z])/g) || []).length >= 4;
}

const sendLead=async payload=>{
  let lastError;
  for(const endpoint of LEAD_ENDPOINTS){
    const controller=new AbortController();
    const timeout=setTimeout(()=>controller.abort(),12000);
    try{
      const response=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json'},signal:controller.signal,body:JSON.stringify(payload)});
      const responseBody=await response.json().catch(()=>null);
      if(!response.ok||responseBody?.ok!==true) throw new Error(`HTTP ${response.status}`);
      return;
    }catch(error){lastError=error}
    finally{clearTimeout(timeout)}
  }
  throw lastError;
};
document.querySelectorAll('.lead-form').forEach(form=>{
  form.addEventListener('submit',async event=>{
    event.preventDefault();
    const status=form.querySelector('.status');
    const submit=form.querySelector('button[type="submit"]');
    if(!form.reportValidity()) return;
    status.className='status';
    status.textContent='Отправляем заявку...';
    submit.disabled=true;
    const data=new FormData(form);
    const params=new URLSearchParams(location.search);
    const name=data.get('name');
    const task=data.get('task');
    const trap=data.get('company_url') || '';
    const payload={
      lead_id:crypto.randomUUID?crypto.randomUUID():Date.now().toString(36),
      task:`${form.dataset.service}: ${task}`,
      telegram:data.get('telegram'),
      name,
      company_url:trap,
      honeypot:trap,
      form_loaded_at,
      elapsed_ms:Math.floor(performance.now()),
      anti_spam:'v1',
      timestamp:new Date().toISOString(),
      utm_source:params.get('utm_source'),
      utm_medium:params.get('utm_medium'),
      utm_campaign:params.get('utm_campaign'),
      referrer:document.referrer||null,
      landing_path:location.pathname
    };
    try{
      const filtered=trap || payload.elapsed_ms<2500 || (looksRandom(name) && looksRandom(task));
      if(!filtered) await sendLead(payload);
      form.innerHTML='<div class="form-success-screen" role="status"><strong>Заявка отправлена</strong><span>Сергей свяжется с вами по указанному контакту.</span></div>';
    }catch(error){
      status.className='status error';
      status.innerHTML='Не удалось отправить. <a href="https://max.ru/u/f9LHodD0cOJMHH2bkm6Jx_dmu9BpX82wn6Yt04EPiXJf8dCkiLitsfmX0T4" target="_blank" rel="noopener">Напишите в MAX</a>';
    }finally{submit.disabled=false}
  });
});
