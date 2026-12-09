"""Narrow v0.11 source precedence audit. No automatic semantic conflict resolution."""
from hashlib import sha256
from zipfile import ZipFile
from src.natural import need

ARCHIVE='2eedcb7ca4e48de954fa592df266d73ccd0ec7c59ae139e58d973345d44bef99'
ROOT='Dynamic_Earth_Engine_v0.11/'
SOURCES={
 '07_Cloud_Development.md':'5beac9ff26d7716d635c46b917a3669cf8e0a6052b8d9be2c7d0580928bd9b84',
 '65_Current_Specification_and_Audit.md':'951876153065efa6fb9e4d5bf6d2ad72bac62179440ef7ac5ef9d26469a49c86',
 '69_Post_v0.10_Gameplay_Research.md':'5f61572c8d216391961a7f4fdf6c4f24a076eee57e3f7a606ec513460ba754f8',
 '73_Current_Gameplay_Integration.md':'7f5e09849440f857a274296232101e2eb72d8cc3e747a50c030c625786ef9d85',
 '78_Integration_Findings_and_Implementation.md':'282199920e034b797468e7fadb39ac58c5bc11e84416e3a619b99fa31cb011c7',
}
RULES={
 ('I11-01','69_Post_v0.10_Gameplay_Research.md','73_Current_Gameplay_Integration.md','reading_entry'):'73/78 are current gameplay reading entries; 69 remains historical; 65–68 still govern authority/science.',
 ('I11-07','07_Cloud_Development.md','73_Current_Gameplay_Integration.md','deployment_boundary'):'M0–3 local core contracts first; remote optional, cloud development retained.',
}

def load(path):
    with open(path,'rb') as f: need(sha256(f.read()).hexdigest()==ARCHIVE,'guidance archive mismatch')
    with ZipFile(path) as z:
        need(all(z.namelist().count(ROOT+k)==1 for k in SOURCES),'guidance member identity')
        result={k:z.read(ROOT+k) for k in SOURCES}
    validate(result)
    return result


def validate(sources):
    need(type(sources) is dict and set(sources)==set(SOURCES),'source inventory')
    for k,v in sources.items():
        need(type(v) is bytes and sha256(v).hexdigest()==SOURCES[k],'source hash mismatch')


def resolve(sources, finding, old, current, topic):
    validate(sources)
    need(all(type(x) is str for x in (finding,old,current,topic)),'conflict key type')
    key=(finding,old,current,topic)
    need(key in RULES,'unlisted conflict: stop and register')
    return dict(finding=finding,topic=topic,old=old,current=current,decision=RULES[key],
                authority='78_Integration_Findings_and_Implementation.md',
                old_sha256=SOURCES[old],current_sha256=SOURCES[current],
                old_text=sources[old].decode('utf-8'),current_text=sources[current].decode('utf-8'))
