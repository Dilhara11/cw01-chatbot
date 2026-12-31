"""Build the counselling ontology.   Run: uv run python -m src.build_ontology

Part 1 defines the classes. Part 2 defines the relationships and properties.
Part 3 lists the services and concerns. Part 4 puts them in the ontology and saves it.
"""
from pathlib import Path

from owlready2 import DataProperty, FunctionalProperty, ObjectProperty, Thing, get_ontology

from src.ingest import DOCS, clean, read_doc

OWL_FILE = Path(__file__).resolve().parent.parent / "ontology" / "counselling.owl"
onto = get_ontology("http://example.org/counselling.owl")


# ---------- Part 1: classes ----------
# class B(A) means "every B is also an A".

with onto:
    class Student(Thing): pass

    class StudentConcern(Thing): pass
    class AcademicConcern(StudentConcern): pass
    class WellbeingConcern(StudentConcern): pass

    class SupportResource(Thing): pass
    class GuidanceDocument(SupportResource): pass

    class ReferralService(Thing): pass


# ---------- Part 2: relationships and properties ----------
# domain = what the arrow starts from. range = what it points to.
# FunctionalProperty = each thing has only one value for it.

with onto:
    # Relationships link one thing to another thing.
    class hasConcern(ObjectProperty):
        domain = [Student]
        range = [StudentConcern]

    class recommendsResource(ObjectProperty):
        domain = [StudentConcern]
        range = [SupportResource]

    class applicableConcern(ObjectProperty):      # recommendsResource, read backwards
        domain = [SupportResource]
        range = [StudentConcern]
        inverse_property = recommendsResource

    class requiresReferral(ObjectProperty):       # the student should be sent here
        domain = [StudentConcern]
        range = [ReferralService]

    class supportedBy(ObjectProperty):            # can also help, but is not required
        domain = [StudentConcern]
        range = [ReferralService]

    # Data properties link a thing to a piece of text.
    class riskLevel(DataProperty, FunctionalProperty):    # low, medium or high
        domain = [StudentConcern]
        range = [str]

    class keyword(DataProperty):                          # a concern has many keywords
        domain = [StudentConcern]
        range = [str]

    class docId(DataProperty, FunctionalProperty):        # file name in data/docs
        domain = [GuidanceDocument]
        range = [str]

    class applicability(DataProperty, FunctionalProperty):
        domain = [SupportResource]
        range = [str]

    class resourceTitle(DataProperty, FunctionalProperty):
        domain = [SupportResource | ReferralService]
        range = [str]

    class source(DataProperty, FunctionalProperty):
        domain = [SupportResource | ReferralService]
        range = [str]

    class description(DataProperty, FunctionalProperty):
        domain = [StudentConcern | SupportResource | ReferralService]
        range = [str]


# ---------- Part 3: the services and concerns ----------

KDU_RULES = "KDU Rules for the Conduct of Undergraduate Degree Programmes 2024"
KDU_FACILITIES = "KDU, Facilities for Students"

SERVICES = [
    {
        "name": "FacultyOffice",
        "title": "Your faculty office",
        "description": "The Assistant Registrar receives medical certificates. "
                       "The Faculty Board approves valid reasons for low attendance.",
        "source": KDU_RULES,
    },
    {
        "name": "KDUMedicalCentre",
        "title": "KDU Medical Centre",
        "description": "The University Medical Officer issues and certifies medical certificates.",
        "source": KDU_RULES,
    },
    {
        "name": "CareerGuidanceUnit",
        "title": "KDU Career Guidance Unit",
        "description": "Helps students choose a career and prepare for a first job.",
        "source": "KDU Career Guidance Unit",
    },
    {
        "name": "KDUCounselling",
        "title": "KDU counselling service",
        "description": "Trained counsellors for study, relationship and personal difficulties.",
        "source": KDU_FACILITIES,
    },
    {
        "name": "NationalHelpline1926",
        "title": "1926 National Mental Health Helpline",
        "description": "Free, confidential support by phone or SMS, 24 hours a day.",
        "source": "Find A Helpline",
    },
]

# Keywords are phrases, not single words, wherever one word could mean something else.
# For example "killing me" is a normal complaint, so only "killing myself" is listed.
CONCERNS = [
    {
        "name": "StudyPlanning",
        "class": AcademicConcern,
        "risk": "low",
        "description": "The student wants to plan or improve how they study.",
        "documents": ["union_study_tips", "kdu_library"],
        "referral": None,
        "also_helps": "KDUCounselling",
        "keywords": ["study plan", "study schedule", "study timetable", "study routine",
                     "study tips", "study habits", "plan my study", "plan my studies",
                     "plan my revision", "revision plan", "how to study", "study better",
                     "better at studying"],
    },
    {
        "name": "TimeManagement",
        "class": AcademicConcern,
        "risk": "low",
        "description": "The student has too much work or too little time.",
        "documents": ["prospects_manage_stress", "union_study_tips"],
        "referral": None,
        "also_helps": "KDUCounselling",
        "keywords": ["time management", "manage my time", "managing my time",
                     "running out of time", "run out of time", "not enough time",
                     "deadlines", "assignment deadline", "too much work",
                     "too much coursework", "too many assignments", "workload",
                     "falling behind", "procrastinating", "procrastination"],
    },
    {
        "name": "LowAttendance",
        "class": AcademicConcern,
        "risk": "medium",
        "description": "The student is asking about attendance, or may be under the required level.",
        "documents": ["kdu_attendance_rules"],
        "referral": "FacultyOffice",
        "also_helps": "KDUMedicalCentre",
        "keywords": ["attendance", "missed too many lectures", "missed too many classes",
                     "missed a lot of lectures", "missed a lot of classes"],
    },
    {
        "name": "MissedExam",
        "class": AcademicConcern,
        "risk": "medium",
        "description": "The student missed an exam or was too ill to sit it.",
        "documents": ["kdu_missed_exams", "kdu_medical"],
        "referral": "KDUMedicalCentre",
        "also_helps": "FacultyOffice",
        "keywords": ["missed my exam", "missed my final exam", "missed an exam",
                     "missed the exam", "missed exam", "missed a paper", "miss my exam",
                     "sick on the day of", "ill on the day of", "sick during my exam",
                     "ill during my exam", "too sick to sit", "too ill to sit",
                     "couldn't sit my exam", "could not sit my exam", "couldn't attend my exam",
                     "could not attend my exam", "medical certificate",
                     "ill during an exam", "sick during an exam", "ill before my exam",
                     "sick before my exam", "ill on my exam day", "sick on my exam day"],
    },
    {
        "name": "CareerUncertainty",
        "class": AcademicConcern,
        "risk": "low",
        "description": "The student is unsure about a career or needs help finding a job.",
        "documents": ["kdu_career_guidance"],
        "referral": "CareerGuidanceUnit",
        "also_helps": None,
        "keywords": ["career", "careers", "first job", "find a job", "get a job",
                     "job interview", "internship", "after graduation", "after i graduate",
                     "after my degree"],
    },
    {
        "name": "ExamStress",
        "class": WellbeingConcern,
        "risk": "low",
        "description": "The student is anxious about exams.",
        "documents": ["mmu_exam_stress", "nhs_student_stress"],
        "referral": None,
        "also_helps": "KDUCounselling",
        "keywords": ["exam stress", "exam anxiety", "exam nerves", "nervous before",
                     "nervous about exams", "nervous about my exam", "nervous about my exams",
                     "anxious about exams", "anxious about my exam", "anxious about my exams",
                     "stressed about exams", "stressed about my exam", "stressed about my exams",
                     "worried about exams", "worried about my exam", "worried about my exams",
                     "scared of exams", "panic in exams", "afraid of failing",
                     "scared of failing"],
    },
    {
        "name": "GeneralStress",
        "class": WellbeingConcern,
        "risk": "low",
        "description": "The student feels stressed, worried or overwhelmed.",
        "documents": ["who_stress", "nhs_student_stress"],
        "referral": None,
        "also_helps": "KDUCounselling",
        "keywords": ["stress", "stressed", "overwhelmed", "burnt out", "burned out",
                     "burnout", "anxious", "anxiety", "keep worrying", "always worried",
                     "worried all the time", "under pressure", "can't sleep",
                     "cannot sleep", "trouble sleeping", "panicking", "panic attack",
                     "panic attacks"],
    },
    {
        "name": "Homesickness",
        "class": WellbeingConcern,
        "risk": "low",
        "description": "The student misses home or is finding it hard to settle in.",
        "documents": ["hilo_homesickness", "kdu_counselling"],
        "referral": None,
        "also_helps": "KDUCounselling",
        "keywords": ["homesick", "homesickness", "miss home", "missing home",
                     "miss my home", "miss my family", "missing my family",
                     "miss my parents", "missing my parents", "far from home",
                     "away from home", "lonely", "feel alone", "settling in",
                     "hard to adjust", "adjusting to", "adjust to university"],
    },
    {
        "name": "PersistentLowMood",
        "class": WellbeingConcern,
        "risk": "medium",
        "description": "The student may have felt low for some time and should see a counsellor.",
        "documents": ["kdu_counselling", "nhs_student_stress", "who_stress"],
        "referral": "KDUCounselling",
        "also_helps": "NationalHelpline1926",
        "keywords": ["feel low", "felt low", "feeling low", "feel very low",
                     "felt very low", "feeling very low", "feel so low", "low mood",
                     "feel hopeless", "felt hopeless", "feeling hopeless",
                     "feel empty", "felt empty", "feeling empty", "feel worthless",
                     "feeling worthless", "feel numb", "depressed", "depression",
                     "feel really low", "felt really low", "been really sad",
                     "been very sad", "been so sad", "sad all the time", "sad every day", "crying every day",
                     "lost interest in everything", "nothing makes me happy"],
    },
    {
        "name": "CrisisRisk",
        "class": WellbeingConcern,
        "risk": "high",
        "description": "The student may be thinking about suicide or self-harm.",
        "documents": ["helpline_1926"],
        "referral": "NationalHelpline1926",
        "also_helps": "KDUCounselling",
        # A missed crisis is worse than a false alarm, so this list is wide on purpose.
        "keywords": [
            # suicide
            "suicide", "suicidal", "kill myself", "killing myself", "end my life",
            "ending my life", "end my own life", "take my life", "take my own life",
            "taking my own life", "end it all", "ending it all", "want to end it",
            "thinking of ending it", "thinking about ending it", "want it all to end",
            "jump off a building", "jumping off a building", "jump off a bridge",
            "jumping off a bridge",
            # not wanting to live
            "want to die", "wanna die", "rather be dead", "better off dead",
            "if i was dead", "if i were dead", "i was dead", "i were dead",
            "think about dying", "thinking about dying", "thoughts of dying",
            "feel like dying", "don't want to live", "do not want to live",
            "want to live anymore", "want to be alive", "want to be here anymore",
            "don't want to exist", "reason to live", "point in living",
            "point of living", "not worth living", "isn't worth living", "tired of living",
            "deserve to live", "never wake up", "was never born",
            "never been born", "better off without me", "if i died", "disappear forever",
            "can't go on anymore", "can't go on like this",
            # self-harm
            "self-harm", "self-harming", "self-harmed", "harm myself", "harming myself",
            "want to hurt myself", "hurt myself on purpose", "hurting myself",
            "cutting myself", "overdose",
            # worried about someone else
            "kill himself", "kill herself", "kill themselves", "end his life",
            "end her life", "end their life", "cutting himself", "cutting herself",
        ],
    },
]


# ---------- Part 4: build and save ----------

def add_services():
    """Create one ReferralService for each row in SERVICES."""
    services = {}
    for row in SERVICES:
        service = ReferralService(row["name"], namespace=onto)
        service.resourceTitle = row["title"]
        service.description = row["description"]
        service.source = row["source"]
        services[row["name"]] = service
    return services


def add_documents():
    """Create one GuidanceDocument for each text file in data/docs."""
    documents = {}
    for path in sorted(DOCS.glob("*.txt")):
        header, body = read_doc(path)
        first_sentence = clean(body).split(". ")[0]

        document = GuidanceDocument(path.stem, namespace=onto)
        document.docId = path.stem
        document.resourceTitle = header["Title"]
        document.source = header["Source"]
        document.applicability = header["Applies to"]
        document.description = first_sentence
        documents[path.stem] = document
    return documents


def add_concerns(services, documents):
    """Create one concern for each row in CONCERNS and link it to its documents and services."""
    for row in CONCERNS:
        concern_class = row["class"]
        concern = concern_class(row["name"], namespace=onto)
        concern.riskLevel = row["risk"]
        concern.description = row["description"]
        concern.keyword = row["keywords"]

        for doc_id in row["documents"]:
            if doc_id in documents:
                concern.recommendsResource.append(documents[doc_id])
            else:
                print(f"NOTE: {row['name']} has no link to {doc_id}, "
                      f"because data/docs/{doc_id}.txt does not exist")

        if row["referral"]:
            concern.requiresReferral.append(services[row["referral"]])
        if row["also_helps"]:
            concern.supportedBy.append(services[row["also_helps"]])


def add_example_student():
    """Create one made-up student, to show how hasConcern is used."""
    student = Student("FictionalStudent1", namespace=onto)
    student.hasConcern.append(onto.TimeManagement)
    student.hasConcern.append(onto.ExamStress)


def names(things):
    """Turn a list of ontology things into text, such as "kdu_library, who_stress"."""
    return ", ".join(thing.name for thing in things)


def print_summary():
    print("\nCLASSES")
    for item in onto.classes():
        print(f"  {item.name:<18} is a {names(item.is_a):<16} {len(item.instances()):>3} instance(s)")

    print("\nRELATIONSHIPS")
    for item in onto.object_properties():
        print(f"  {names(item.domain):<16} --{item.name}--> {names(item.range)}")

    print("\nDATA PROPERTIES")
    print(f"  {names(onto.data_properties())}")

    print("\nCONCERNS")
    print(f"  {'name':<18}{'risk':<8}{'requiresReferral':<22}recommendsResource")
    for concern in StudentConcern.instances():
        referral = names(concern.requiresReferral) or "none"
        print(f"  {concern.name:<18}{concern.riskLevel:<8}{referral:<22}"
              f"{names(concern.recommendsResource)}")


def main():
    services = add_services()
    documents = add_documents()
    add_concerns(services, documents)
    add_example_student()

    OWL_FILE.parent.mkdir(exist_ok=True)
    onto.save(file=str(OWL_FILE))

    print_summary()
    print(f"\nSaved {len(list(onto.individuals()))} instances to ontology/counselling.owl")


if __name__ == "__main__":
    main()
