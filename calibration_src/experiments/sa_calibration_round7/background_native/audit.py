"""Inventory the shipped game and relevant pointer, key and offscreen callsites without booting it."""
from pathlib import Path
import collections,json,hashlib,platform,shutil,struct,subprocess,zipfile
from experiments.ordinary_reward_hooks193.audit import ARCHIVE
from .offscreen_probe import HERE,R6,ROOT,RETAIL,digest
CHECKS={
 'mod':{
  'communicationmod.ChoiceScreenUtils#setCursorPosition':('com.badlogic.gdx.Input.setCursorPosition','InputHelper.updateFirst'),
  'communicationmod.CommandExecutor#executeClickCommand':('com.badlogic.gdx.Input.setCursorPosition',),
  'communicationmod.CommandExecutor#executeKeyCommand':('InputActionPatch.doKeypress','InputActionPatch.key','InputHelper.updateFirst'),
  'communicationmod.CommandExecutor#getKeycode':('CARD_2','CONFIRM','InputActionSet.selectCard_2','InputActionSet.confirm'),
  'communicationmod.patches.InputActionPatch$JustPressedPatch#Prefix':('InputActionPatch.key','SpireReturn.Return','SpireReturn.Continue')},
 'retail':{
  'com.badlogic.gdx.backends.lwjgl.LwjglInput#setCursorPosition':('org.lwjgl.input.Mouse.setCursorPosition',),
  'org.lwjgl.input.Mouse#setCursorPosition':('InputImplementation.setCursorPosition',),
  'org.lwjgl.opengl.MacOSXDisplay#setCursorPosition':('MacOSXNativeMouse.setCursorPosition',),
  'org.lwjgl.opengl.MacOSXNativeMouse#setCursorPosition':('nSetCursorPosition',),
  'com.megacrit.cardcrawl.screens.select.HandCardSelectScreen#prep':('com.badlogic.gdx.Input.setCursorPosition',),
  'com.megacrit.cardcrawl.screens.select.HandCardSelectScreen#update':('InputAction.isJustPressed',),
  'com.megacrit.cardcrawl.desktop.DesktopLauncher#main':('LwjglApplication.<init>',),
  'com.megacrit.cardcrawl.helpers.controller.CInputHelper#initializeIfAble':('org.lwjgl.opengl.Display.isActive',)},
}
def run():
    origin=R6/'game';jar=origin/'desktop-1.0.jar';cm=origin/'mods/CommunicationMod.jar';tool=origin/'ModTheSpire.jar'
    assert digest(jar)==RETAIL
    proof={}
    for jar_type,rules in CHECKS.items():
        lib=jar if jar_type=='retail' else cm
        names=tuple(rules);out=subprocess.run([origin/'jre/bin/java','-cp',str(ARCHIVE/'oracle_work/tools/classes')+':'+str(tool),'DumpNativeBytecode',lib,*names],capture_output=True,text=True,check=True).stdout
        for segment in out.split('CLASS ')[1:]:
            cl=segment.splitlines()[0]
            for body in segment.split('\nMETHOD ')[1:]:
                sig,_,op=body.partition('\n');name=cl+'#'+sig.split('(')[0]
                if name in rules:
                    assert all(x in op for x in rules[name]),name
                    proof[name]=dict(contains=rules[name],sha256=hashlib.sha256(op.encode()).hexdigest())
    assert set(proof)==set().union(*CHECKS.values())
    with zipfile.ZipFile(jar) as z:
        refs={k:[] for k in ('org/lwjgl/input/Mouse','org/lwjgl/input/Keyboard','org/lwjgl/opengl/Display','java/awt/Robot')}
        for n in z.namelist():
            if not n.startswith('com/megacrit/') or not n.endswith('.class'):continue
            b=z.read(n)
            for r in refs:
                if r.encode() in b:refs[r].append(n)
        libs={n:struct.unpack_from('<H',z.read(n),18)[0] for n in ('liblwjgl64.so','libgdx64.so','libgdx-freetype64.so')}
    fresh=ROOT/'experiments/sa_calibration_round6/fresh'
    all_rows=[json.loads(s) for s in (fresh/'ACTIONS.jsonl').read_text().splitlines()]
    return dict(machine=platform.machine(),retail=RETAIL,communication_mod=digest(cm),methods=proof,direct_game_references=refs,
                linux_elf_machine=libs,available_host_tools={n:shutil.which(n) for n in ('Xvfb','docker','podman','qemu-system-x86_64','limactl')},
                r6_total=len(all_rows),r6_os_key_steps=[a['index'] for a in all_rows if a.get('wire_type')=='physical_hand_key'],
                r6_source_digest={n:digest(fresh/n) for n in ('ACTIONS.jsonl','PHYSICAL.jsonl','keys.swift')})
if __name__=='__main__':
    result=run();(HERE/'INPUT_AUDIT.json').write_text(json.dumps(result,indent=2)+'\n');print(len(result['methods']),result['r6_os_key_steps'])
