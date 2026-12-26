"""Align native stock toolbar with measured Plotly title. Presentation only.

No widget relocation in the DOM, no chart or session-state mutation. The default
is a normal flow row, restored whenever the title or safe space is unavailable.
"""

# Specificity deliberately exceeds the V3315 width-gated rules. The new class is
# applied only by the geometry check, and only on the stock chart workspace.
SCOPE = '.st-key-min3313_chart_first .st-key-min3194_chart_workspace.st-key-min3194_chart_workspace.st-key-min3194_chart_workspace.st-key-min3194_chart_workspace'
BAR = '.st-key-min3193_chart_toolbar'


def hotfix_css():
    return '<style>' + f'''
{SCOPE} {BAR} {{position:static!important;inset:auto!important;max-width:100%!important;width:min(100%,450px)!important;margin:0 0 0 auto!important;z-index:auto!important;}}
{SCOPE} [data-testid="stLayoutWrapper"]:has(> {BAR}) {{display:block!important;}}
{SCOPE}.min33151-inline {BAR} {{position:absolute!important;inset:auto!important;left:var(--min33151-left)!important;top:var(--min33151-top)!important;width:450px!important;max-width:450px!important;margin:0!important;padding:0!important;z-index:8!important;}}
{SCOPE}.min33151-inline [data-testid="stLayoutWrapper"]:has(> {BAR}) {{display:contents!important;}}
{SCOPE} {BAR} [data-testid="stColumn"]:nth-child(1) {{flex:1 1 125px!important;min-width:110px!important;}}
{SCOPE} {BAR} [data-testid="stColumn"]:nth-child(4) {{flex:0 0 110px!important;width:110px!important;}}
@media(max-width:600px) {{
  {SCOPE} {BAR} {{width:100%!important;}}
  {SCOPE} {BAR} [data-testid="stColumn"]:nth-child(4) {{flex:1 1 106px!important;min-width:106px!important;}}
}}
''' + '</style>'


# Exposed as a separate script for browser geometry regression tests. Native
# Streamlit widgets stay mounted in their original order and keep focus/state.
JS = r'''(function(){
  let d,w;
  try { w=window.parent; d=w.document; } catch (_) { return; }
  const rootSel='.st-key-min3313_chart_first .st-key-min3194_chart_workspace';
  const barSel='.st-key-min3193_chart_toolbar';
  const flag='min33151-inline';
  const width=450, edge=12, safety=16;
  let timer;
  function reset(root){
    root.classList.remove(flag);
    root.style.removeProperty('--min33151-left');
    root.style.removeProperty('--min33151-top');
  }
  function overlaps(a,b,pad=0){
    return a.left < b.right+pad && a.right > b.left-pad && a.top < b.bottom+pad && a.bottom > b.top-pad;
  }
  function textRect(node){
    const rs=[node,...node.querySelectorAll('tspan')].map(n=>n.getBoundingClientRect()).filter(r=>r.width>0&&r.height>0);
    if(!rs.length) return {left:0,right:0,top:0,bottom:0,width:0,height:0};
    const left=Math.min(...rs.map(r=>r.left)),right=Math.max(...rs.map(r=>r.right));
    const top=Math.min(...rs.map(r=>r.top)),bottom=Math.max(...rs.map(r=>r.bottom));
    return {left,right,top,bottom,width:right-left,height:bottom-top};
  }
  function place(){
    const root=d.querySelector(rootSel);
    if(!root) return;
    try {
      const bar=root.querySelector(barSel);
      const chart=root.querySelector('.st-key-min3194_plot [data-testid="stPlotlyChart"] .js-plotly-plot');
      if(!bar || !chart || !chart.getBoundingClientRect().width){reset(root);return;}
      const plot=chart.getBoundingClientRect(), ws=root.getBoundingClientRect();
      // Prefer the actual SVG first line over Python's text width approximation.
      const texts=Array.from(chart.querySelectorAll('.annotation-text'));
      const title=texts.find(t=>/MIN CHỨNG KHOÁN|MIN TRADING/i.test(t.textContent||''));
      const first=title && title.querySelector('tspan.line');
      if(!first || plot.width<1100 || ws.width<1100){reset(root);return;}
      const line=textRect(first);
      // A stacked identity (no company on first line) can remain in flow.
      // Measure every other visible line/annotation as an obstacle, too.
      const h=Math.max(34,bar.getBoundingClientRect().height);
      const right=Math.min(ws.right,plot.right)-edge, left=right-width;
      const top=(line.top+line.bottom-h)/2;
      const target={left,right,top,bottom:top+h};
      const obstacles=texts.flatMap(t=>{
        const lines=Array.from(t.querySelectorAll(':scope > tspan.line'));
        return lines.length?lines:[t];
      }).filter(t=>t!==first).map(textRect).filter(r=>r.width>0&&r.height>0);
      const modebars=Array.from(chart.querySelectorAll('.modebar')).map(t=>t.getBoundingClientRect()).filter(r=>r.width>0&&r.height>0);
      const plotMargin=chart._fullLayout && chart._fullLayout._size;
      const priceTop=plotMargin && Number.isFinite(plotMargin.t) ? plot.top+plotMargin.t : null;
      if(!line.width || !line.height || h>60 || left<line.right+safety || top<plot.top || target.bottom>plot.bottom || (priceTop===null || target.bottom>priceTop-4) || obstacles.some(r=>overlaps(target,r,4)) || modebars.some(r=>overlaps(target,r,2))){reset(root);return;}
      // Switch out of flow first, then measure again: the chart shifts upwards.
      root.style.setProperty('--min33151-left',Math.round(left-ws.left)+'px');
      root.style.setProperty('--min33151-top',Math.round(top-ws.top)+'px');
      root.classList.add(flag);
      const chart2=chart.getBoundingClientRect(), line2=textRect(first);
      const parent=bar.offsetParent;
      if(!parent || !root.contains(parent)){reset(root);return;}
      const pr=parent.getBoundingClientRect();
      const right2=Math.min(root.getBoundingClientRect().right,chart2.right)-edge;
      const px=right2-width-pr.left-parent.clientLeft+parent.scrollLeft;
      const py=(line2.top+line2.bottom-h)/2-pr.top-parent.clientTop+parent.scrollTop;
      root.style.setProperty('--min33151-left',Math.round(px)+'px');
      root.style.setProperty('--min33151-top',Math.round(py)+'px');
      const actual=bar.getBoundingClientRect();
      if(actual.left < line2.right+safety-1 || Math.abs((actual.top+actual.bottom-line2.top-line2.bottom)/2)>5 || actual.right>chart2.right+1){reset(root);return;}
    } catch (_) { reset(root); }
  }
  function tick(){
    // Stop polling when Streamlit has removed this zero-height component.
    if(w!==window && (!window.frameElement || !window.frameElement.isConnected)){clearInterval(timer);return;}
    place();
  }
  place(); timer=window.setInterval(tick,220);
  window.addEventListener('pagehide',()=>clearInterval(timer),{once:true});
})();'''


def inject():
    import streamlit.components.v1 as components
    components.html('<script>'+JS+'</script>',height=0)
