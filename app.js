// Off the Record site behaviour. Everything degrades gracefully: without JS the
// whole archive is visible; with "reduce motion" on, nothing animates.
(function(){
  var d=document, $=function(q,el){return (el||d).querySelector(q)}, $$=function(q,el){return [].slice.call((el||d).querySelectorAll(q))};
  var store={get:function(k){try{return localStorage.getItem(k)}catch(e){return null}},set:function(k,v){try{localStorage.setItem(k,v)}catch(e){}}};
  var toastT, toast=function(msg){var t=$('#toast');t.textContent=msg;t.classList.add('on');clearTimeout(toastT);toastT=setTimeout(function(){t.classList.remove('on')},1800)};

  // Scroll reveal
  var els=$$('.reveal'), reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(reduce||!('IntersectionObserver' in window)){els.forEach(function(e){e.classList.add('in')})}
  else{var io=new IntersectionObserver(function(en){en.forEach(function(x){if(x.isIntersecting){x.target.classList.add('in');io.unobserve(x.target)}})},{rootMargin:'0px 0px -12% 0px',threshold:0.15});els.forEach(function(e){io.observe(e)})}
  // Anything opened via a link (#story) should be revealed immediately
  function revealHash(){var t=location.hash&&d.getElementById(location.hash.slice(1));if(t){t.classList.add('in');var a=t.closest('.issue');if(a)a.classList.add('open')}}
  revealHash(); window.addEventListener('hashchange',revealHash);

  // Section filters
  $$('.fl').forEach(function(b){b.addEventListener('click',function(){
    var f=b.dataset.f;
    $$('.fl').forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false')});
    $$('.ibody > *').forEach(function(el){
      var ef=el.dataset.f;
      el.classList.toggle('is-hidden', f!=='all' && ef!==f && el.dataset.f2!==f);
      if(f!=='all') el.classList.add('in');
    });
    $$('.issue').forEach(function(a){var any=$$('.ibody > [data-f]:not(.is-hidden)',a).length;a.classList.toggle('is-hidden',f!=='all'&&!any)});
    $('#announce').textContent=f==='all'?'Showing every section':'Showing '+b.textContent+' only';
    if(window.ScrollTrigger)ScrollTrigger.refresh();
    var first=f==='all'?null:$('.ibody > [data-f="'+f+'"]:not(.is-hidden), .ibody > [data-f2="'+f+'"]:not(.is-hidden)');
    if(first){var y=first.getBoundingClientRect().top+scrollY-120;
      if(window.otrLenis)window.otrLenis.scrollTo(y,{duration:.8});else scrollTo({top:y,behavior:'smooth'})}
  })});

  // Show all issues (off by default: latest issue + back-issue strip)
  var sa=$('#showall');
  function setAll(on){d.body.classList.toggle('show-all',on);if(sa)sa.checked=on;
    $$('.issue:not(.latest) .reveal').forEach(function(e){e.classList.add('in')});
    if(window.ScrollTrigger)setTimeout(function(){ScrollTrigger.refresh()},50)}
  if(sa)sa.addEventListener('change',function(){setAll(sa.checked)});
  // Links to an older issue (covers, Called it list) open everything first, then scroll there
  d.addEventListener('click',function(e){
    var a=e.target.closest('a[href^="#issue-"]'); if(!a)return;
    var t=d.getElementById(a.getAttribute('href').slice(1)); if(!t)return;
    e.preventDefault(); closeDrawer();
    if(!t.classList.contains('latest')&&!d.body.classList.contains('show-all'))setAll(true);
    setTimeout(function(){var y=t.getBoundingClientRect().top+scrollY-60;
      if(window.otrLenis)window.otrLenis.scrollTo(y,{duration:1});else scrollTo({top:y,behavior:'smooth'});
      history.replaceState(null,'',a.getAttribute('href'))},120);
  },true);

  // Called it / Fucked it drawers (pop-up cards)
  var bg=$('#drawer-bg'), lastFocus=null, cur=null;
  var pairs=[[$('#calls'),$('.calls-btn')],[$('#fucked'),$('.fucked-btn')]].filter(function(p){return p[0]});
  function openDrawer(dr,btn){if(!dr)return;closeDrawer(true);lastFocus=d.activeElement;cur=[dr,btn];dr.classList.add('open');dr.setAttribute('aria-hidden','false');bg.hidden=false;
    requestAnimationFrame(function(){bg.classList.add('on')});if(btn)btn.setAttribute('aria-expanded','true');
    if(window.otrLenis)window.otrLenis.stop();$('.drawer-x',dr).focus()}
  function closeDrawer(keep){if(!cur)return;var dr=cur[0],btn=cur[1];cur=null;dr.classList.remove('open');dr.setAttribute('aria-hidden','true');
    if(keep===true)return;bg.classList.remove('on');
    setTimeout(function(){if(!cur)bg.hidden=true},250);if(btn)btn.setAttribute('aria-expanded','false');if(window.otrLenis)window.otrLenis.start();if(lastFocus)lastFocus.focus()}
  pairs.forEach(function(p){var dr=p[0],btn=p[1];
    if(btn)btn.addEventListener('click',function(){dr.classList.contains('open')?closeDrawer():openDrawer(dr,btn)});
    $('.drawer-x',dr).addEventListener('click',function(){closeDrawer()});});
  if(bg)bg.addEventListener('click',function(){closeDrawer()});
  d.addEventListener('keydown',function(e){if(e.key==='Escape')closeDrawer()});
  window.otrCloseDrawer=function(){closeDrawer()};

  // Share one story
  $$('.share').forEach(function(b){b.addEventListener('click',function(){
    var url=location.origin+location.pathname+'#'+b.dataset.id, title=b.dataset.title+' · Off the Record';
    if(navigator.share){navigator.share({title:title,url:url}).catch(function(){})}
    else if(navigator.clipboard){navigator.clipboard.writeText(url).then(function(){toast('Link copied')},function(){prompt('Copy this link',url)})}
  })});

  // Listen (reads the issue aloud with the phone's own voice)
  var speaking=null;
  $$('.listen').forEach(function(b){
    if(!('speechSynthesis' in window)){b.hidden=true;return}
    b.addEventListener('click',function(){
      var a=b.closest('.issue');
      if(speaking===a){speechSynthesis.cancel();return}
      speechSynthesis.cancel();
      var parts=[$('h2',a).textContent+'.'];
      $$('.ibody > *:not(.is-hidden)',a).forEach(function(el){
        $$('h3,h4,.dek,.bl,.story p,.brk p,.row b,.row span',el).forEach(function(t){parts.push(t.textContent.trim())});
      });
      var u=new SpeechSynthesisUtterance(parts.join(' \n'));u.lang='en-CA';u.rate=1;
      u.onend=u.onerror=function(){speaking=null;$$('.listen').forEach(function(x){x.setAttribute('aria-pressed','false');x.innerHTML='<span aria-hidden="true">▶</span> Listen'})};
      speaking=a; b.setAttribute('aria-pressed','true'); b.innerHTML='<span aria-hidden="true">■</span> Stop';
      speechSynthesis.speak(u);
    });
  });
})();

// ---- v3: pinned cover, stacking cards, called-it stamps (scroll-driven) ----
(function(){
  var reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(reduce) return;
  var d=document;
  var cards=[].slice.call(d.querySelectorAll('.ibody > .story, .ibody > .brk'));
  var rows=[].slice.call(d.querySelectorAll('.score .row'));
  var clamp=function(x){return Math.max(0,Math.min(1,x))}, ease=function(t){return 1-Math.pow(1-t,3)};
  // Stick each card so its whole text has scrolled into view before the next one slides over it
  function placeCards(){
    var vh=Math.min(innerHeight,(window.visualViewport&&visualViewport.height)||innerHeight), groups={};
    // the folder cover waits a beat so the last story can be read all the way down
    [].slice.call(d.querySelectorAll('.ibody > .closer')).forEach(function(cl){cl.style.marginTop=Math.round(vh*0.4)+'px'});

    cards.forEach(function(c){var k=c.parentNode;groups[k.parentNode.id]=(groups[k.parentNode.id]||0)+1;var i=groups[k.parentNode.id];
      c.style.top=Math.min(64+i*6, vh-c.offsetHeight-12)+'px';});
  }
  // stamps slam once when they come into view (scrubbing them by scroll made them jitter)
  if('IntersectionObserver' in window){
    var slam=function(margin){return new IntersectionObserver(function(en,io){en.forEach(function(x){if(!x.isIntersecting)return;io.unobserve(x.target);
      var s=x.target.querySelector('.ci,.cstamp2');if(s)s.classList.add('slammed')})},{rootMargin:'0px 0px '+margin+' 0px'})};
    var ioR=slam('-20%'),ioC=slam('-55%');
    rows.forEach(function(r){ioR.observe(r)});
    [].slice.call(d.querySelectorAll('.ibody > .closer')).forEach(function(c){ioC.observe(c)});
  } else [].slice.call(d.querySelectorAll('.ci,.cstamp2')).forEach(function(s){s.classList.add('slammed')});
  // iPhone fires resize as the toolbar hides mid-scroll: only re-place on real width changes or our own refresh
  var lastW=innerWidth;
  addEventListener('resize',function(e){if(e.isTrusted&&innerWidth===lastW)return;lastW=innerWidth;placeCards()});
  addEventListener('load',placeCards);
  // re-measure when compact mode or filters change card heights
  d.addEventListener('click',function(e){if(e.target.closest('.fl,.expand,#showall,.toggle,summary'))setTimeout(placeCards,60)});
  if(d.fonts&&d.fonts.ready)d.fonts.ready.then(placeCards);
  placeCards();
})();

// ---- v4: Lenis smooth scrolling + GSAP cover and sideways issue strip ----
(function(){
  var reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(reduce||!window.gsap||!window.ScrollTrigger) return;
  gsap.registerPlugin(ScrollTrigger);
  if(window.Lenis){
    var lenis=new Lenis({lerp:0.09,smoothWheel:true,anchors:{offset:-56}});
    lenis.on('scroll',ScrollTrigger.update);
    gsap.ticker.add(function(t){lenis.raf(t*1000)}); gsap.ticker.lagSmoothing(0);
    window.otrLenis=lenis;
  }
  // Cover: everything on the masthead starts blacked out; the bars wipe off, THEN the stamp slams, then the file leaves
  var mast=document.getElementById('folder'), bars=[];
  ['.logo','h1','.tg','.il','.il2'].forEach(function(q){var el=mast.querySelector(q);if(!el)return;
    var b=document.createElement('i');b.className='mbar';b.setAttribute('aria-hidden','true');mast.appendChild(b);bars.push([b,el])});
  // Position bars without touching their transform (GSAP owns that), and only when the width really changes
  function placeBars(){var m=mast.getBoundingClientRect(),sc=m.width/mast.offsetWidth||1;
    bars.forEach(function(p){var el=p[1],r;
      if(el.tagName.toLowerCase()==='svg'){r=el.getBoundingClientRect()}else{var rg=document.createRange();rg.selectNodeContents(el);r=rg.getBoundingClientRect()}
      var st=p[0].style;st.left=((r.left-m.left)/sc-6)+'px';st.top=((r.top-m.top)/sc-3)+'px';st.width=(r.width/sc+12)+'px';st.height=(r.height/sc+6)+'px'})}
  var lastW=innerWidth;
  placeBars(); if(document.fonts&&document.fonts.ready)document.fonts.ready.then(placeBars);
  addEventListener('resize',function(){if(innerWidth!==lastW){lastW=innerWidth;placeBars()}});
  ScrollTrigger.config({ignoreMobileResize:true});
  var tl=gsap.timeline({scrollTrigger:{trigger:'#cover .pin',start:'top top',end:'+=150%',pin:true,scrub:0.6}});
  tl.to('#hint',{opacity:0,duration:.08},0)
    .to(bars.map(function(p){return p[0]}),{scaleX:0,transformOrigin:'right center',duration:.3,stagger:.06,ease:'power2.inOut'},.02)
    .fromTo('#cstamp',{opacity:0,scale:2.6,rotate:-9},{opacity:1,scale:1,rotate:-9,duration:.18,ease:'back.out(3)',immediateRender:false},.52)
    .to('#folder',{yPercent:-55,scale:.72,rotate:-5,opacity:.12,duration:.3,ease:'power2.in'},.78);
  // Every issue: vertical scroll slides the covers sideways
  var strip=document.getElementById('strip');
  if(strip){
    gsap.to(strip,{x:function(){return -Math.max(0,strip.scrollWidth-strip.parentNode.clientWidth)},ease:'none',
      scrollTrigger:{trigger:'#back .pin',start:'top top',end:function(){return '+='+Math.max(1,strip.scrollWidth-strip.parentNode.clientWidth)},pin:true,scrub:0.5,invalidateOnRefresh:true}});
  }
  // Back issues: a sideways swipe or trackpad scroll moves the strip too
  var backEl=document.getElementById('back');
  if(backEl&&strip){
    var go=function(dy){if(window.otrLenis)window.otrLenis.scrollTo(window.otrLenis.targetScroll+dy);else window.scrollBy(0,dy)};
    backEl.addEventListener('wheel',function(e){if(Math.abs(e.deltaX)>Math.abs(e.deltaY)){e.preventDefault();e.stopPropagation();go(e.deltaX*2.5)}},{passive:false});
    var sx=0,sy=0,lx=0,horiz=null;
    backEl.addEventListener('touchstart',function(e){var t=e.touches[0];sx=lx=t.clientX;sy=t.clientY;horiz=null},{passive:true});
    backEl.addEventListener('touchmove',function(e){var t=e.touches[0];
      if(horiz===null&&(Math.abs(t.clientX-sx)>8||Math.abs(t.clientY-sy)>8))horiz=Math.abs(t.clientX-sx)>Math.abs(t.clientY-sy);
      if(horiz){e.preventDefault();go((lx-t.clientX)*3);lx=t.clientX}},{passive:false});
  }
  // keep pinned sections in sync when compact mode/filters change the page height
  document.addEventListener('click',function(e){if(e.target.closest('.fl,.expand,#showall,.toggle,summary'))setTimeout(function(){ScrollTrigger.refresh()},80)});
  addEventListener('load',function(){ScrollTrigger.refresh()});
})();

// ---- v7: redaction bars sit on top of every line of text, then wipe off when the story arrives ----
(function(){
  var reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(reduce) return;
  var d=document, cards=[].slice.call(d.querySelectorAll('.ibody > .story, .ibody > .brk'));
  var groups=[['.hl span',0.12,'h'],['.dek .rd',0.38,''],['.bl .rd, .brk > p .rd, .story > p .rd',0.62,'']];
  function build(card){
    [].slice.call(card.querySelectorAll('.rbar')).forEach(function(b){b.remove()});
    if(card.classList.contains('revealed'))return;
    var cr=card.getBoundingClientRect(), ox=cr.left+card.clientLeft, oy=cr.top+card.clientTop;
    groups.forEach(function(g){
      [].slice.call(card.querySelectorAll(g[0])).forEach(function(el){
        [].slice.call(el.getClientRects()).forEach(function(r,i){
          if(r.width<2)return;
          var b=d.createElement('i');b.className='rbar'+(g[2]?' '+g[2]:'');b.setAttribute('aria-hidden','true');
          b.style.left=(r.left-ox-3)+'px';b.style.top=(r.top-oy-1)+'px';b.style.width=(r.width+6)+'px';b.style.height=(r.height+2)+'px';
          b.style.transitionDelay=(g[1]+i*0.07)+'s';card.appendChild(b);
        });
      });
    });
  }
  function reveal(card){if(card.classList.contains('revealed'))return;card.classList.add('revealed');
    [].slice.call(card.querySelectorAll('.rbar')).forEach(function(b){requestAnimationFrame(function(){b.classList.add('gone')})});
    setTimeout(function(){[].slice.call(card.querySelectorAll('.rbar')).forEach(function(b){b.remove()})},2200)}
  function buildAll(){cards.forEach(function(c){if(c.offsetParent!==null)build(c)})}
  // reveal when the reveal-on-scroll class lands
  var mo=new MutationObserver(function(ms){ms.forEach(function(m){var c=m.target;if(c.classList.contains('in')&&!c.classList.contains('revealed'))setTimeout(function(){reveal(c)},120)})});
  cards.forEach(function(c){mo.observe(c,{attributes:true,attributeFilter:['class']})});
  var lastW=innerWidth;
  function init(){buildAll();cards.forEach(function(c){if(c.classList.contains('in'))reveal(c)})}
  if(d.fonts&&d.fonts.ready)d.fonts.ready.then(init);else init();
  addEventListener('resize',function(){if(innerWidth!==lastW){lastW=innerWidth;buildAll()}});
  // cards that were hidden (filters / show all) have nothing to cover when they appear
  d.addEventListener('click',function(e){if(e.target.closest('.fl,#showall,.toggle,a[href^="#issue-"]'))setTimeout(function(){cards.forEach(function(c){if(c.offsetParent!==null&&!c.classList.contains('revealed')&&c.classList.contains('in'))reveal(c)})},200)});
})();
// ---- Bread and Circuses: writer/kind chips + match clock (from reference/bread-and-circuses.html) ----
(function(){
  var d=document, $$=function(q,c){return [].slice.call((c||d).querySelectorAll(q))};
  var reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
  var row=d.querySelector('.bcf');
  $$('.fl').forEach(function(b){b.addEventListener('click',function(){
    if(!row)return; row.hidden=b.dataset.f!=='circus';
    $$('.bcc').forEach(function(x){x.setAttribute('aria-pressed',x.dataset.w==='all'?'true':'false')});
  })});
  $$('.bcc').forEach(function(c){c.addEventListener('click',function(){
    $$('.bcc').forEach(function(x){x.setAttribute('aria-pressed',x===c?'true':'false')});
    $$('.ibody > .bc').forEach(function(card){
      var ok=c.dataset.w==='all'||(c.dataset.w&&card.dataset.writer===c.dataset.w)||(c.dataset.k&&card.dataset.kind===c.dataset.k);
      card.classList.toggle('is-hidden',!ok); if(ok)card.classList.add('in');
    });
    $$('.issue').forEach(function(a){a.classList.toggle('is-hidden',!$$('.ibody > .bc:not(.is-hidden)',a).length)});
    if(window.ScrollTrigger)ScrollTrigger.refresh();
  })});
  // match clock: runs to 90:00 once the curtain has opened
  function runClock(k){ if(k._t)clearInterval(k._t); var s=0; k.textContent='00:00';
    k._t=setInterval(function(){ s+=7; if(s>=5400){s=5400;clearInterval(k._t)} var m=Math.floor(s/60),ss=s%60; k.textContent=(m<10?'0':'')+m+':'+(ss<10?'0':'')+ss; },40); }
  $$('.bc [data-clock]').forEach(function(k){
    var card=k.closest('.bc');
    function go(){ setTimeout(function(){runClock(k)}, reduce?0:2400) }
    if(card.classList.contains('in')){go();return}
    var mo=new MutationObserver(function(){ if(card.classList.contains('in')){mo.disconnect();go()} });
    mo.observe(card,{attributes:true,attributeFilter:['class']});
  });
})();
// ---- Good News: writer chips ----
(function(){
  var d=document, $$=function(q,c){return [].slice.call((c||d).querySelectorAll(q))};
  var row=d.querySelector('.gnf');
  $$('.fl').forEach(function(b){b.addEventListener('click',function(){
    if(!row)return; row.hidden=b.dataset.f!=='good';
    $$('.gnc').forEach(function(x){x.setAttribute('aria-pressed',x.dataset.w==='all'?'true':'false')});
  })});
  $$('.gnc').forEach(function(c){c.addEventListener('click',function(){
    $$('.gnc').forEach(function(x){x.setAttribute('aria-pressed',x===c?'true':'false')});
    $$('.ibody > .gn').forEach(function(card){
      var ok=c.dataset.w==='all'||card.dataset.writer===c.dataset.w;
      card.classList.toggle('is-hidden',!ok); if(ok)card.classList.add('in');
    });
    $$('.issue').forEach(function(a){a.classList.toggle('is-hidden',!$$('.ibody > .gn:not(.is-hidden)',a).length)});
    if(window.ScrollTrigger)ScrollTrigger.refresh();
  })});
})();
// ---- Special edition intro: code rain + "HAPPY CYBER MONTH!" types out once it scrolls into view ----
(function(){
  var sec=document.getElementById('cyintro'); if(!sec)return;
  var reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
  var ch='01ABCDEF#$%&*<>/\\=+', r='', sd=7, rnd=function(){sd=(sd*9301+49297)%233280;return sd/233280};
  for(var y=0;y<110;y++){var l='';for(var x=0;x<70;x++)l+=rnd()<.55?ch[Math.floor(rnd()*ch.length)]:' ';r+=l+'\n'}
  sec.querySelector('.rain').textContent=r;
  var big=sec.querySelector('.big'), txt=big.getAttribute('data-text');
  if(reduce){sec.classList.add('done');return}
  big.innerHTML='<span class="cur"></span>';
  function type(){var i=0;var t=setInterval(function(){i++;big.innerHTML='';big.appendChild(document.createTextNode(txt.slice(0,i)));
      var c=document.createElement('span');c.className='cur';big.appendChild(c);
      if(i>=txt.length){clearInterval(t);setTimeout(function(){big.classList.add('glitch');sec.classList.add('done')},250)}},75)}
  if(!('IntersectionObserver' in window)){type();return}
  var io=new IntersectionObserver(function(en){if(en[0].isIntersecting&&en[0].intersectionRatio>.45){io.disconnect();setTimeout(type,300)}},{threshold:[0,.45,.6]});
  io.observe(sec);
})();

// ---- the stamp button hides on the cover and sign-off; looping scenes pause off screen ----
(function(){
  if(!('IntersectionObserver' in window))return;
  var d=document,fabs=[].slice.call(d.querySelectorAll('.fab')),hide=[d.getElementById('cover'),d.querySelector('.signoff')].filter(Boolean),on={};
  if(fabs.length&&hide.length){var io=new IntersectionObserver(function(en){en.forEach(function(x){on[hide.indexOf(x.target)]=x.isIntersecting});
    var aw=Object.keys(on).some(function(k){return on[k]});fabs.forEach(function(f){f.classList.toggle('away',aw)})});hide.forEach(function(el){io.observe(el)})}
  var pio=new IntersectionObserver(function(en){en.forEach(function(x){x.target.classList.toggle('paused',!x.isIntersecting)})},{rootMargin:'200px 0px'});
  [].slice.call(d.querySelectorAll('.bc,.gn,.cyintro')).forEach(function(el){pio.observe(el)});
})();
