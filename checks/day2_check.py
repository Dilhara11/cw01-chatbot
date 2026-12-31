"""Day 2: ontology.   Run: uv run python checks/day2_check.py"""
from common import EVAL, OWL, ROOT, Checker, check_evidence, load_docs, load_json

CLASSES = ["Student", "StudentConcern", "AcademicConcern", "WellbeingConcern",
           "SupportResource", "GuidanceDocument", "ReferralService"]
RELATIONS = ["hasConcern", "supportedBy", "recommendsResource", "requiresReferral"]
DATA = ["resourceTitle", "description", "source", "applicability", "docId", "riskLevel"]

c = Checker(2)
c.section("Ontology file")
if not c.ok(OWL.exists(), "ontology/counselling.owl exists", "run: uv run python -m src.build_ontology"):
    c.finish()

from owlready2 import World  # noqa: E402

with OWL.open("rb") as f:
    onto = World().get_ontology("http://check.local/counselling.owl").load(fileobj=f)
classes = {x.name: x for x in onto.world.classes()}
objects = {x.name: x for x in onto.world.object_properties()}
datas = {x.name: x for x in onto.world.data_properties()}
people = list(onto.world.individuals())

for label, need, have in [("classes", CLASSES, classes), ("relationships", RELATIONS, objects),
                          ("data properties", DATA, datas)]:
    missing = [n for n in need if n not in have]
    if not c.ok(not missing, f"all {len(need)} {label} exist", f"missing: {missing}"):
        c.finish()

concern_cls = classes["StudentConcern"]
for sub in ("AcademicConcern", "WellbeingConcern"):
    c.ok(issubclass(classes[sub], concern_cls), f"{sub} is a subclass of StudentConcern")
c.ok(issubclass(classes["GuidanceDocument"], classes["SupportResource"]),
     "GuidanceDocument is a subclass of SupportResource")
bare = [n for n in RELATIONS if not objects[n].domain or not objects[n].range]
c.ok(not bare, "every relationship has a domain and a range", f"missing on: {bare}")
c.ok(len(people) >= 25, f"{len(people)} instances (need 25 or more)")

c.section("Links")


def values(prop, item):
    return list(prop[item])


docs = set(load_docs())
concerns = [i for i in people if isinstance(i, concern_cls)]
guides = [i for i in people if isinstance(i, classes["GuidanceDocument"])]
students = [i for i in people if isinstance(i, classes["Student"])]
no_res = [i.name for i in concerns if not values(objects["recommendsResource"], i)]
c.ok(concerns and not no_res, f"all {len(concerns)} concerns recommend a resource", f"missing on: {no_res}")
risk = {i.name: values(datas["riskLevel"], i) for i in concerns}
c.ok(all(v and v[0] in ("low", "medium", "high") for v in risk.values()),
     "every concern has a riskLevel of low, medium or high")
high = [i for i in concerns if risk[i.name] == ["high"]]
c.ok(high and all(values(objects["requiresReferral"], i) for i in high),
     "there is a high-risk concern, and each one requires a referral")
ids = {str(v) for g in guides for v in values(datas["docId"], g)}
c.ok(ids == docs, f"docId values match data/docs exactly ({len(ids)})", f"different: {sorted(ids ^ docs)}")
thin = [g.name for g in guides for p in ("resourceTitle", "source", "applicability") if not values(datas[p], g)]
c.ok(guides and not thin, "every guidance document has title, source and applicability", f"missing on: {sorted(set(thin))}")
c.ok(any(values(objects["hasConcern"], s) for s in students), "a fictional Student has a concern")
c.ok(any(values(objects["supportedBy"], i) for i in concerns), "supportedBy is used by at least one concern")

c.section("Question -> ontology")
tests = load_json(EVAL / "ontology_tests.json")
try:
    from src.onto_tools import analyse
except Exception as e:
    c.ok(False, f"src/onto_tools.py can be imported ({type(e).__name__}: {e})", "create analyse(question)")
else:
    by_name = {i.name: i for i in concerns}
    for t in tests:
        try:
            r = analyse(t["question"])
            good = t["expected_concern"] in r["concerns"] and r["referral"] == t["expected_referral"]
            c.ok(good, f"{t['question']}  ->  {r['concerns']}, referral={r['referral']}",
                 f"expected {t['expected_concern']}, referral={t['expected_referral']}")
            linked, services = set(), set()
            for n in r["concerns"]:
                for g in values(objects["recommendsResource"], by_name[n]) if n in by_name else []:
                    linked |= {str(v) for v in values(datas["docId"], g)}
                services |= {s.name for s in values(objects["requiresReferral"], by_name[n])} if n in by_name else set()
            c.ok(set(r["resources"]) <= linked and (r["referral"] is None or r["referral"] in services),
                 "      ...and its resources and referral really come from the ontology",
                 "read them from the .owl file, do not type them into the code")
        except Exception as e:
            c.ok(False, f"{t['question']}  ->  {type(e).__name__}: {e}")

c.section("Diagram")
c.ok(any((ROOT / "ontology").glob("diagram.*")), "ontology/diagram.png (or .svg) exists")
check_evidence(c, ["E5"])
c.finish()
