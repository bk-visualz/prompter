import pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
(ROOT/'tests'/'out').mkdir(exist_ok=True)
import asyncio
from playwright.async_api import async_playwright
T=str(ROOT/'tests'/'fixtures')+'/'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={'width':1400,'height':850})
        pg=await ctx.new_page(); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m: m.type=='error' and errs.append('C:'+m.text))
        await pg.goto('file://'+str(ROOT/'build'/'prompter.html')+''); await pg.wait_for_timeout(500)
        async with ctx.expect_page() as pi: await pg.click('#openT')
        tp=await pi.value; tp.on('pageerror',lambda e:errs.append('T:'+str(e)))
        await tp.set_viewport_size({'width':1024,'height':768})
        await pg.set_input_files('#fIn',T+'script.docx'); await pg.wait_for_timeout(1500)
        print('after docx', await pg.evaluate("S.blocks.map(b=>b.type+':'+(b.title||'')+':'+(b.text||'').slice(0,50))"))
        await pg.set_input_files('#fIn',T+'script.pdf'); await pg.wait_for_selector('.modal')
        await pg.click('.modal button:has-text(\"As script\")'); await pg.wait_for_timeout(1500)
        print('pdf text:', await pg.evaluate("JSON.stringify(S.blocks[S.edit].text)"))
        await pg.set_input_files('#fIn',T+'script.pdf'); await pg.wait_for_selector('.modal')
        await pg.click('.modal button:has-text(\"As slides\")'); await pg.wait_for_timeout(2000)
        await pg.set_input_files('#fIn',T+'deck.pptx'); await pg.wait_for_timeout(2500)
        print('types', await pg.evaluate("S.blocks.map(b=>b.type).join(',')"))
        n=await pg.evaluate("S.blocks.length")
        # go live on pptx slide 2
        await pg.evaluate("cue(S.blocks.findIndex(b=>b.type==='pptx')+1)"); await pg.wait_for_timeout(1500)
        await pg.screenshot(path=str(ROOT/'tests'/'out'/'c2.png')); await tp.screenshot(path=str(ROOT/'tests'/'out'/'t2.png'))
        # delete + undo
        await pg.evaluate("del(0)"); print('after del', await pg.evaluate("S.blocks.length"), n)
        await pg.click('#status button'); print('after undo', await pg.evaluate("S.blocks.length"))
        # reload persistence
        await pg.wait_for_timeout(800); await pg.reload(); await pg.wait_for_timeout(1000)
        print('persisted', await pg.evaluate("S.blocks.length"))
        print(errs); await b.close()
asyncio.run(main())
