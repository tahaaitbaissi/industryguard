import re, pathlib
base = pathlib.Path("../../sprint2/bpmn")
names = {"P1_Acquisition_layout.bpmn": "P1_acquisition_analyse",
         "P2_Traitement_layout.bpmn": "P2_traitement_alerte",
         "P3_Cycle_layout.bpmn": "P3_cycle_vie_modele",
         "P4_Onboarding_layout.bpmn": "P4_onboarding_actif"}
def swap_bounds(m):
    x, y, w, h = m.groups()
    return f'<dc:Bounds x="{y}" y="{x}" width="{h}" height="{w}" />'
def swap_wp(m):
    x, y = m.groups()
    return f'<di:waypoint x="{y}" y="{x}" />'
for src_name, out_name in names.items():
    t = (base / src_name).read_text(encoding="utf-8")
    t = re.sub(r'<dc:Bounds x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"\s*/>', swap_bounds, t)
    t = re.sub(r'<di:waypoint x="([\d.]+)" y="([\d.]+)"\s*/>', swap_wp, t)
    (base / f"{out_name}_vertical.bpmn").write_text(t, encoding="utf-8")
print("vertical bpmn rebuilt")
