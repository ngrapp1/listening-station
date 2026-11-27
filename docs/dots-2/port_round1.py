# Ports round 1's six studies (docs/dots-1/demos.js) to the round-2 shell as b0.js, changing only what the
# true-black switch needs: the ground colour and the ghost dots. Run: python docs/dots-2/port_round1.py
import os, re
H = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(H, "..", "dots-1", "demos.js"), encoding="utf8").read()

def rep(a, b, n=None):
    global s
    assert a in s, a[:70]
    s = s.replace(a, b)

a = s.index("const INK = "); b = s.index("\n", s.index("const mmss")) + 1
s = s[:a] + s[b:]                                              # inks, bayer, fonts now come from lib.js
s = s[:s.index("function drawFig(")]                           # so does drawFig
rep('"#version 300 es\\nprecision highp float;\\n" + frag', '"#version 300 es\\nprecision highp float;\\nuniform vec3 gnd; uniform float blk;\\n" + frag')
rep("gl.useProgram(p); set(gl, u);", "gl.useProgram(p); gl.uniform3f(u(\"gnd\"), GR[0] / 255, GR[1] / 255, GR[2] / 255); gl.uniform1f(u(\"blk\"), BLACK ? 1 : 0); set(gl, u);")
rep("vec3 plate = vec3(0.035, 0.037, 0.042) * (0.8 + 0.4 * uv.y) + light * 0.015;", "vec3 plate = (vec3(0.035, 0.037, 0.042) * (0.8 + 0.4 * uv.y) + light * 0.015) * (1.0 - blk);")
rep("o = vec4(on ? ink : vec3(0.043, 0.047, 0.059), 1.0);", "o = vec4(on ? ink : gnd, 1.0);")
rep("vec3 ground = vec3(0.043, 0.047, 0.059),", "vec3 ground = gnd,")
rep("col = ink * 0.12;", "col = ink * 0.12 * (1.0 - blk);")
rep("teal : teal * 0.08;", "teal : teal * 0.08 * (1.0 - blk);")
rep("amber : ink * 0.1;", "amber : ink * 0.1 * (1.0 - blk);")
rep("d[y * 4] = 11; d[y * 4 + 1] = 12; d[y * 4 + 2] = 15; d[y * 4 + 3] = 255;", "d[y * 4] = GR[0]; d[y * 4 + 1] = GR[1]; d[y * 4 + 2] = GR[2]; d[y * 4 + 3] = 255;")
rep("b.fillStyle = v > bayer(x, y) ? rgb(INK, 0.22) : rgb(INK, 0.05); b.fillRect(x, y, 1, 1);", "const lit = v > bayer(x, y); if (!lit && !GHOST) continue; b.fillStyle = lit ? rgb(INK, 0.22) : rgb(INK, 0.05); b.fillRect(x, y, 1, 1);")
rep("x.drawImage(this.base, 0, 0);", "x.drawImage(this.base, 0, 0);")
rep('const gl = canvas.getContext("webgl2", { antialias: false, preserveDrawingBuffer: true });', "const gl = getGL(canvas);")
s = "// Round 1's six studies on the round-2 shell (ported by port_round1.py; edit docs/dots-1/demos.js, not this file).\n" + s
s += '''
["any level, never blended", "any level, never blended (the dots fade)", "on or off, three inks", "on or off, one ink tinted by the lamp", "two levels of teal plus amber; ghost dots only when true black is off", "two levels of one ink, plus amber and red"].forEach((r, i) => DEMOS[i].rule = r);
'''
open(os.path.join(H, "b0.js"), "w", encoding="utf8").write(s)
print("b0.js")
