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
        # add live block after the script and start capture
        await pg.click('#addL'); await pg.wait_for_timeout(200)
        await pg.click('text=Pick window to show…'); await pg.wait_for_timeout(500)
        await pg.evaluate("cue(0)"); await pg.wait_for_timeout(200)
        async def tap(i):
            await both(pg,tp,f"__pad.b[{i}]=true"); await pg.wait_for_timeout(80)
            await both(pg,tp,f"__pad.b[{i}]=false"); await pg.wait_for_timeout(600)
        stops = await pg.evaluate("paraStops()")
        print('paragraph stops', stops)
        assert len(stops) >= 4 and stops[0] == 0
        # D-pad down walks paragraph by paragraph
        seen = []
        for _ in range(len(stops) - 1):
            await tap(13); seen.append(round(await pg.evaluate("S.pos"), 4))
        print('D-pad down positions', seen)
        assert all(abs(a - b) < 0.002 for a, b in zip(seen, stops[1:])), 'D-pad down did not land on paragraphs'
        # D-pad up goes back one paragraph
        await tap(12); up = round(await pg.evaluate("S.pos"), 4); print('D-pad up ->', up)
        assert abs(up - stops[-2]) < 0.002
        # L1 start, R1 end
        await tap(5); end = await pg.evaluate("[S.pos, maxPos()]"); print('R1 end', [round(x,3) for x in end])
        assert abs(end[0] - end[1]) < 0.002
        await tap(4); print('L1 start', await pg.evaluate("S.pos")); assert await pg.evaluate("S.pos") < 0.001
        # D-pad right/left change speed
        sp = await pg.evaluate("S.settings.speed"); await tap(15); sp2 = await pg.evaluate("S.settings.speed"); await tap(14)
        print('speed', sp, '->', sp2, '->', await pg.evaluate("S.settings.speed")); assert sp2 == sp + 0.5
        # D-pad down past the last paragraph moves on to the next block (the live window)
        await tap(5)
        await tap(13); await pg.wait_for_timeout(1200)
        print('current type', await pg.evaluate("S.blocks[S.current].type"))
        await pg.screenshot(path=str(ROOT/'tests'/'out'/'c3.png')); await tp.screenshot(path=str(ROOT/'tests'/'out'/'t3.png'))
        print(errs); await b.close()
asyncio.run(main())
