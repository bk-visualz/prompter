import pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
(ROOT/'tests'/'out').mkdir(exist_ok=True)
import asyncio
from playwright.async_api import async_playwright
FAKE = """
// fake 'PowerPoint window': animated canvas, standing in for getDisplayMedia
navigator.mediaDevices.getDisplayMedia = async () => {
  const c=document.createElement('canvas'); c.width=1280; c.height=760; const x=c.getContext('2d'); let f=0;
  setInterval(()=>{ x.fillStyle='#ccc'; x.fillRect(0,0,1280,40); x.fillStyle='#fff'; x.fillRect(0,40,1280,720);
    x.fillStyle='#c0392b'; x.font='bold 70px sans-serif'; x.fillText('Live PowerPoint '+(f++),80,300); }, 33);
  return c.captureStream(30);
};
window.__pad={b:Array(17).fill(false), y:0, l2:0, r2:0};
navigator.getGamepads = () => [{id:'DualSense Wireless Controller (STANDARD GAMEPAD Vendor: 054c Product: 0ce6)', connected:true, buttons:__pad.b.map((p,i)=>({pressed: i===6?__pad.l2>0.1: i===7?__pad.r2>0.1: p, value: i===6?__pad.l2: i===7?__pad.r2: (p?1:0)})), axes:[0,__pad.y,0,0]}];
"""
async def both(a,b,js):
    await a.evaluate(js); await b.evaluate(js)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':1400,'height':850})
        await ctx.add_init_script(FAKE)
        pg=await ctx.new_page(); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m: m.type=='error' and errs.append('C:'+m.text))
        await pg.goto('file://'+str(ROOT/'build'/'prompter.html')+''); await pg.wait_for_timeout(500)
        await pg.evaluate("indexedDB.deleteDatabase('prompter')")
        async with ctx.expect_page() as pi: await pg.click('#openT')
        tp=await pi.value; tp.on('pageerror',lambda e:errs.append('T:'+str(e)))
        await tp.set_viewport_size({'width':1024,'height':768}); await pg.wait_for_timeout(800)
        # gamepad: stick scroll on welcome script
        p0=await pg.evaluate("S.pos")
        await both(pg,tp,"__pad.y=1"); await pg.wait_for_timeout(1000); await both(pg,tp,"__pad.y=0")
        print('stick scroll', p0, '->', round(await pg.evaluate("S.pos"),3), 'display', await tp.evaluate("document.querySelector('.content').style.transform"))
        await pg.evaluate("handleKey('Home')"); await pg.wait_for_timeout(100)
        # R2 pedal forward, then L2 pedal back
        await both(pg,tp,"__pad.r2=1"); await pg.wait_for_timeout(500); await both(pg,tp,"__pad.r2=0")
        fwd=await pg.evaluate("S.pos"); print('R2 pedal fwd', round(fwd,3))
        await both(pg,tp,"__pad.l2=1"); await pg.wait_for_timeout(250); await both(pg,tp,"__pad.l2=0")
        back=await pg.evaluate("S.pos"); print('L2 pedal back', round(back,3))
        assert fwd > 0.2 and back < fwd, 'pedals did not move the script'
        print('pad label', await pg.text_content('#pad'))
        await pg.evaluate("handleKey('Home')"); await pg.wait_for_timeout(100)
        # X button play
        await both(pg,tp,"__pad.b[0]=true"); await pg.wait_for_timeout(100); await both(pg,tp,"__pad.b[0]=false"); await pg.wait_for_timeout(400)
        print('playing', await pg.evaluate("S.playing"), 'padUI', await pg.text_content('#pad'))
        await both(pg,tp,"__pad.b[0]=true"); await pg.wait_for_timeout(100); await both(pg,tp,"__pad.b[0]=false"); await pg.wait_for_timeout(100)
        # add live block, capture, R1 to it
        await pg.click('#addL'); await pg.wait_for_timeout(200)
        await pg.click('text=Pick window to show…'); await pg.wait_for_timeout(500)
        await both(pg,tp,"__pad.b[5]=true"); await pg.wait_for_timeout(100); await both(pg,tp,"__pad.b[5]=false")
        await pg.wait_for_timeout(1200)
        print('current type', await pg.evaluate("S.blocks[S.current].type"))
        await pg.screenshot(path=str(ROOT/'tests'/'out'/'c3.png')); await tp.screenshot(path=str(ROOT/'tests'/'out'/'t3.png'))
        print(errs); await b.close()
asyncio.run(main())
