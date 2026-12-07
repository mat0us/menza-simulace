/* Samostatný soubor: lokální uložení voleb, bez rodičovského iframe. */
(() => {
  const errorBox=document.getElementById('preview-error');
  const report=error=>{
    errorBox.hidden=false;
    errorBox.textContent='Simulaci se nepodařilo spustit: '+String(error?.message||error||'neznámá chyba');
  };
  // Upozornění ResizeObserver není chyba aplikace; prohlížeč ho vyvolá při změně rozměrů v témže snímku.
  const benign=message=>/ResizeObserver loop/.test(String(message||''));
  window.addEventListener('error',event=>{
    if(benign(event.message||event.error?.message)){event.stopImmediatePropagation();return;}
    report(event.error||event.message);
  });
  window.addEventListener('unhandledrejection',event=>report(event.reason));
  if(window.openai?.setWidgetState)return;
  // Stejný klíč jako původní náhled: již uložené volby zůstávají dostupné.
  const key=`codex:visualization-widget-state-v2:${JSON.stringify([location.pathname,location.search])}`;
  let state=null;
  try{state=JSON.parse(localStorage.getItem(key)||'null');}catch{}
  window.openai={
    widgetState:state,
    async setWidgetState(next){
      const serialized=JSON.stringify(next);
      if(new TextEncoder().encode(serialized).length>16384)throw new Error('Příliš velké nastavení');
      const saved=JSON.parse(serialized);
      this.widgetState=saved;
      try{localStorage.setItem(key,serialized);}catch{}
      queueMicrotask(()=>window.dispatchEvent(new CustomEvent('openai:set_globals',{detail:{globals:{widgetState:saved}}})));
    }
  };
})();
