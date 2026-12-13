import sys,re,subprocess
from resolve070 import resolve,pat
from pathlib import Path
root=Path('merge070/crates/larp-shader/src/emit')
def p(n):return root/n
def ch(n,x):resolve('crates/larp-shader/src/emit/'+n,x)
ch('by_hash.rs',['o','t','o','o'])
ch('by_hash/reflection_tests.rs',['o'])
ch('lower.rs',['o','t','t','o','o','t','t'])
s=p('lower.rs').read_text(encoding="utf-8")
u=subprocess.check_output(['git','-C',__import__('os').environ['VODKA_UPSTREAM'],'show','ad61e45:crates/larp-shader/src/emit/lower.rs'],text=True,encoding="utf-8")
# vendor helpers that do not already exist in our source
a=u.index('static HOST_RDNA2:');b=u.index('/// `LARP_COHERENT_VIEWS`',a)
s=s.replace('static HOST_IS_AMD:',u[a:b]+'\nstatic HOST_IS_AMD:',1)
s=s.replace('pub fn bvh_fences_enabled() -> bool {\n    host_is_amd()','pub fn bvh_fences_enabled() -> bool {\n    amd_switch("LARP_BVH_FENCES")')
# retain old lower-image helper used by local tests while supporting upstream tests
s=s.replace('pub(super) fn emit_program(native: &NativeProgram, p: &ir::Program) -> Vec<u8> {','fn lower_program(native: &NativeProgram, p: &ir::Program) -> super::Lowered {',1).replace('let lowered = super::lower(&super::Parts {','super::lower(&super::Parts {',1)
# remove duplicate scalar and move tests from prior backport; upstream moved these to translation_tests
i=s.index('    fn dxil_records(dxil: &[u8]',s.index('    pub(super) fn dxil_records'))
j=s.index('    #[test]\n    fn int_image_load_emits_texture_load_i32()',i)
s=s[:i]+s[j:]
mark='    /// The program\'s user data and DXIL, lowered with user-data rows'
i=s.index(mark)
s=s[:i]+'''    pub(super) fn emit_program(native: &NativeProgram, p: &ir::Program) -> Vec<u8> {
        lower_program(native, p).dxil
    }

    fn lower_image_load_cs_with(load: [u32; 2], body: &[u32]) -> super::Lowered {
        let native = image_program(&[&load[..], body].concat());
        let p = ir::build(&native.code, native.wave64, native.vgprs).expect("ir::build");
        lower_program(&native, &p)
    }

'''+s[i:]
p('lower.rs').write_text(s, encoding="utf-8", newline="\n")
ch('mod.rs',['o','o','t','t','+'])
s=p('mod.rs').read_text(encoding="utf-8")
s=s.replace('pub use lower::{host_is_amd,','pub use lower::{host_is_rdna2, set_host_rdna2, host_is_amd,',1)
# retain per-shader no_live_quads policy and integrate new kill continuation inside it
s=s.replace('if no_live_quads() {','if no_live_quads().takes(live_quads_host(), by_hash::hash(c)) {',1)
i=s.index('pub fn no_live_quads() -> bool {')
j=s.index('\n}',i)+2
s=s[:i]+s[j:]
s=s.replace('kills_go_on_key_of(no_live_quads(),','kills_go_on_key_of(no_live_quads() != &NoLiveQuads::Off,')
# detect variant names later
p('mod.rs').write_text(s, encoding="utf-8", newline="\n")
ch('shader.rs',['o','o'])
ch('rayquery.rs',['o'])
resolve('crates/larp-shader/src/lib.rs',['+'])
