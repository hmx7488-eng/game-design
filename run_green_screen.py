"""对已生成的边框原图执行品红幕抠窗（不重新调 API）
输出 _rgba.png + _window.json 供 compose 使用
min_size_ratio=0.82 保证窗口至少 590px (82% 画布宽度)"""
import sys, os, json
sys.path.insert(0, 'D:/project/demo/libtv-cli')
from ai_border_gen import chroma_key_to_alpha

d = 'D:/project/demo/img/borders/ai'
for f in sorted(os.listdir(d)):
    if f.endswith('.png') and '_rgba' not in f and not f.startswith('_'):
        path = os.path.join(d, f)
        print(f'处理: {f}')
        result = chroma_key_to_alpha(path, color='magenta',
                                     dilate_margin=8, min_size_ratio=0.82)
        if result:
            print(f'  -> RGBA: {result}')
            json_path = result.replace('.png', '_window.json')
            if os.path.exists(json_path):
                with open(json_path) as jf:
                    rect = json.load(jf)
                print(f'  -> 窗口: {rect}')
print('\n完成')
