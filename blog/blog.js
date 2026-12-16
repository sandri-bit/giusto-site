/* Blog da Giusto: rolagem suave, revelação, barra de progresso, filtro por assunto, sumário ativo,
   copiar link e inscrição na newsletter. */
(function(){
  const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $=(s,c=document)=>c.querySelector(s), $$=(s,c=document)=>[...c.querySelectorAll(s)];

  let lenis=null;
  if(!reduce && window.Lenis){ lenis=new Lenis({lerp:.09,smoothWheel:true}); }
  $$('a[href^="#"]').forEach(a=>a.addEventListener('click',ev=>{
    const el=document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1))); if(!el) return;
    ev.preventDefault(); lenis?lenis.scrollTo(el,{offset:-24}):el.scrollIntoView({behavior:reduce?'auto':'smooth'});
    history.replaceState(null,'',a.getAttribute('href'));
  }));

  /* revelação */
  if(reduce||!('IntersectionObserver' in window)){ $$('.rv').forEach(e=>e.classList.add('in')); }
  else{
    const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target);}}),{rootMargin:'0px 0px -6% 0px'});
    $$('.rv').forEach(e=>io.observe(e));
  }

  /* aviso */
  const toast=$('#toast'); let tt;
  const avisar=m=>{ if(!toast) return; toast.textContent=m; toast.classList.add('on'); clearTimeout(tt); tt=setTimeout(()=>toast.classList.remove('on'),2600); };

  /* filtro por assunto (?categoria=IA abre já filtrado) */
  const chips=$$('.filters button'), cards=$$('#lista .card'), empty=$('.empty');
  function filtrar(cat){
    chips.forEach(b=>b.classList.toggle('on',b.dataset.f===cat));
    let n=0; cards.forEach(c=>{ const ok=!cat||c.dataset.cat===cat; c.hidden=!ok; if(ok){n++; c.classList.add('in');} });
    if(empty) empty.hidden=n>0;
    const u=new URL(location); cat?u.searchParams.set('categoria',cat):u.searchParams.delete('categoria'); history.replaceState(null,'',u);
  }
  chips.forEach(b=>b.addEventListener('click',()=>filtrar(b.dataset.f)));
  const ini=new URLSearchParams(location.search).get('categoria');
  if(ini && chips.some(b=>b.dataset.f===ini)){ filtrar(ini); $('.b-list')?.scrollIntoView(); }

  /* sumário: marca a seção que está na tela */
  const links=$$('.toc a'), secs=links.map(a=>document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)))).filter(Boolean);
  const bar=$('.progress');
  function tick(){
    const vh=innerHeight, y=scrollY;
    if(bar){ const h=document.documentElement.scrollHeight-vh; bar.style.transform=`scaleX(${h>0?y/h:0})`; }
    let at=-1; secs.forEach((s,i)=>{ if(s.getBoundingClientRect().top<vh*0.3) at=i; });
    links.forEach((a,i)=>a.classList.toggle('on',i===at));
  }
  if(lenis){ lenis.on('scroll',tick); requestAnimationFrame(function r(t){lenis.raf(t);requestAnimationFrame(r);}); }
  addEventListener('scroll',tick,{passive:true}); tick();

  /* copiar link */
  $$('[data-copy]').forEach(b=>b.addEventListener('click',async()=>{
    try{ await navigator.clipboard.writeText(b.dataset.copy); avisar('Link copiado.'); }catch(_){ avisar(b.dataset.copy); }
  }));
  $$('[data-share]').forEach(a=>a.addEventListener('click',()=>{
    try{ window.va&&window.va('event',{name:'compartilhar_blog',data:{rede:a.dataset.share}}); }catch(_){}
    try{ (window.dataLayer=window.dataLayer||[]).push({event:'compartilhar_blog',rede:a.dataset.share}); }catch(_){}
  }));

  /* newsletter: enquanto a plataforma de envio não está ligada, só registra o evento e avisa.
     Para ligar: definir data-endpoint no <form> (ex.: função da Central que grava o contato). */
  $$('form[data-news]').forEach(f=>f.addEventListener('submit',async ev=>{
    ev.preventDefault();
    const email=f.email.value.trim();
    if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)){ avisar('Confira o e-mail.'); f.email.focus(); return; }
    try{ window.va&&window.va('event',{name:'inscricao_newsletter',data:{pagina:location.pathname}}); }catch(_){}
    try{ (window.dataLayer=window.dataLayer||[]).push({event:'inscricao_newsletter'}); }catch(_){}
    const url=f.dataset.endpoint;
    if(!url){ avisar('Inscrições abrem em breve.'); return; }
    {
      try{ const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email,newsletter:'Faro',origem:location.pathname})}); if(!r.ok) throw 0; }
      catch(_){ avisar('Não deu certo agora. Tente de novo em instantes.'); return; }
    }
    f.classList.add('ok'); $('small',f).textContent='Pronto! Você vai receber a próxima edição da Faro.'; avisar('Inscrição feita.');
  }));
})();
