import json
from libtv_cli.compose import compose

with open('D:/project/demo/img/ad_template_v7.json', encoding='utf-8') as f:
    template = json.load(f)

compose(
    'D:/project/demo/img/ex02.mp4',
    'D:/project/demo/img/borders/styled/border_jade_v3.png',
    template,
    'D:/project/demo/img/materials_output_v3',
    'D:/project/demo/img/test_quality_fix_v9.mp4',
    seed=42
)
