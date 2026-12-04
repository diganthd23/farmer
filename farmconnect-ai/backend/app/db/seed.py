"""Deterministic, idempotent seed script for Sullia / Dakshina Kannada demo data.

Every seeded user, group, and job is marked ``is_simulated=True`` so the UI can
clearly display a "Demo data" badge.
"""

import random
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.db.session import SessionLocal
from app.models.capability import (
    Group,
    GroupMember,
    WorkerAvailability,
    WorkerEquipmentAbility,
    WorkerEquipmentOwnership,
    WorkerSkill,
)
from app.models.catalog import (
    Crop,
    CropTask,
    EquipmentType,
    Skill,
    Task,
    TaskEquipmentRequirement,
    TaskRequiredSkill,
)
from app.models.job import (
    Application,
    Booking,
    BookingWorker,
    Job,
    JobEquipmentArrangement,
    JobRequirement,
)
from app.models.operations import Attendance, MatchingConfig, Notification, PaymentStatus, WageRecord
from app.models.user import FarmerProfile, Location, User, UserRole, WorkerProfile

LOCATIONS_DATA = [
    ("Sullia", "Sullia", 12.5646, 75.3879, "ಸುಳ್ಯ", "सुल्या"),
    ("Bellare", "Sullia", 12.6418, 75.3490, "ಬೆಳ್ಳಾರೆ", "बेल्लारे"),
    ("Subrahmanya", "Kadaba", 12.6634, 75.6164, "ಸುಬ್ರಹ್ಮಣ್ಯ", "सुब्रह्मण्य"),
    ("Puttur", "Puttur", 12.7595, 75.2041, "ಪುತ್ತೂರು", "पुत्तूर"),
    ("Kadaba", "Kadaba", 12.7351, 75.4754, "ಕಡಬ", "कडबा"),
    ("Panja", "Sullia", 12.6345, 75.4892, "ಪಂಜ", "पंजा"),
    ("Guttigar", "Sullia", 12.5961, 75.5342, "ಗುತ್ತಿಗಾರು", "गुत्तिगार"),
    ("Aranthodu", "Sullia", 12.5230, 75.4320, "ಅರಂತೋಡು", "अरण्तोडु"),
    ("Jalsoor", "Sullia", 12.5621, 75.3428, "ಜಾಲ್ಸೂರು", "जालसूर"),
    ("Sampaje", "Sullia", 12.4910, 75.5651, "ಸಂಪಾಜೆ", "संपजे"),
]

CROPS_DATA = [
    ("arecanut", "arecanut", "Arecanut", "ಅಡಿಕೆ", "सुपारी"),
    ("coconut", "coconut", "Coconut", "ತೆಂಗು", "नारियल"),
    ("paddy", "paddy", "Paddy", "ಭತ್ತ", "धान"),
    ("rubber", "rubber", "Rubber", "ರಬ್ಬರ್", "रबर"),
    ("pepper", "pepper", "Black Pepper", "ಕಾಳುಮೆಣಸು", "काली मिर्च"),
    ("banana", "banana", "Banana", "ಬಾಳೆ", "केला"),
    ("cashew", "cashew", "Cashew", "ಗೋಡಂಬಿ", "काजू"),
    ("sugarcane", "sugarcane", "Sugarcane", "ಕಬ್ಬು", "गन्ना"),
    ("vegetables", "vegetables", "Vegetables", "ತರಕಾರಿ", "सब्जियां"),
    ("coffee", "coffee", "Coffee", "ಕಾಫಿ", "कॉफी"),
]

SKILLS_DATA = [
    ("ploughing", "ploughing", "Ploughing", "ಉಳುಮೆ", "जुताई"),
    ("sowing", "sowing", "Sowing", "ಬಿತ್ತನೆ", "बुवाई"),
    ("transplanting", "transplanting", "Transplanting", "ನಾಟಿ ಕೆಲಸ", "रोपाई"),
    ("weeding", "weeding", "Weeding", "ಕಳೆ ಕೀಳುವುದು", "निराई"),
    ("spraying", "spraying", "Spraying", "ಔಷಧಿ ಸಿಂಪಡಣೆ", "छिड़काव"),
    ("irrigation", "irrigation", "Irrigation", "ನೀರಾವರಿ", "सिंचाई"),
    ("harvesting", "harvesting", "Harvesting", "ಕೊಯ್ಲು", "कटाई"),
    ("areca_climbing", "areca_climbing", "Areca Climbing", "ಅಡಿಕೆ ಮರ ಹತ್ತುವುದು", "सुपारी चढ़ाई"),
    ("coconut_climbing", "coconut_climbing", "Coconut Climbing", "ತೆಂಗು ಹತ್ತುವುದು", "नारियल चढ़ाई"),
    ("rubber_tapping", "rubber_tapping", "Rubber Tapping", "ರಬ್ಬರ್ ಟ್ಯಾಪಿಂಗ್", "रबर टैपिंग"),
    ("tractor_operation", "tractor_operation", "Tractor Driving", "ಟ್ರ್ಯಾಕ್ಟರ್ ಚಾಲನೆ", "ट्रैक्टर चलाना"),
    ("packing", "packing", "Sorting & Packing", "ಪ್ಯಾಕಿಂಗ್", "पैकिंग"),
    ("repair", "repair", "Tool Repair", "ಉಪಕರಣ ದುರಸ್ತಿ", "औजार मरम्मत"),
    ("livestock_care", "livestock_care", "Livestock Care", "ಪಶು ಪಾಲನೆ", "पशुपालन"),
]

EQUIPMENT_DATA = [
    ("tractor", "tractor", "Tractor", "ಟ್ರ್ಯಾಕ್ಟರ್", "ट्रैक्टर", True, "LMV-TRACTOR"),
    ("power_tiller", "power_tiller", "Power Tiller", "ಪವರ್ ಟಿಲ್ಲರ್", "पावर टिलर", False, None),
    ("sprayer", "sprayer", "Power Sprayer", "ಸ್ಪ್ರೇಯರ್", "स्प्रेयर", False, None),
    ("water_pump", "water_pump", "Water Pump", "ನೀರಿನ ಪಂಪ್", "पानी पंप", False, None),
    ("sickle", "sickle", "Sickle", "ಕುಡುಗೋಲು", "दरांती", False, None),
    ("ladder", "ladder", "Climbing Ladder", "ಏಣಿ", "सीढ़ी", False, None),
    ("harvester", "harvester", "Harvester", "ಕೊಯ್ಲು ಯಂತ್ರ", "हार्वेस्टर", True, "HEAVY-AGRI"),
]

# (code, icon, en, kn, hi, min_exp, req_lic, lic_type, skills, equip, safety_en, safety_kn, safety_hi)
TASKS_DATA = [
    (
        "ploughing",
        "ploughing",
        "Ploughing",
        "ಉಳುಮೆ",
        "जुताई",
        1,
        False,
        None,
        ["ploughing"],
        ["power_tiller"],
        "Check blade clearance before starting tiller.",
        "ಟಿಲ್ಲರ್ ಪ್ರಾರಂಭಿಸುವ ಮೊದಲು ಬ್ಲೇಡ್ ಪರಿಶೀಲಿಸಿ.",
        "टिलर शुरू करने से पहले ब्लेड जांचें।",
    ),
    (
        "sowing",
        "sowing",
        "Sowing",
        "ಬಿತ್ತನೆ",
        "बुवाई",
        0,
        False,
        None,
        ["sowing"],
        [],
        "Wear sun hat and carry drinking water.",
        "ಬಿಸಿಲಿನಿಂದ ರಕ್ಷಣೆಗೆ ಟೋಪಿ ಮತ್ತು ನೀರು ಇಟ್ಟುಕೊಳ್ಳಿ.",
        "धूप से बचने के लिए टोपी और पानी साथ रखें।",
    ),
    (
        "transplanting",
        "transplanting",
        "Transplanting",
        "ನಾಟಿ",
        "रोपाई",
        0,
        False,
        None,
        ["transplanting"],
        [],
        "Protect feet in muddy fields; wash after work.",
        "ಕೆಸರು ಗದ್ದೆಯಲ್ಲಿ ಕಾಲಿನ ರಕ್ಷಣೆ ಮಾಡಿ.",
        "कीचड़ वाले खेत में पैरों की सुरक्षा करें।",
    ),
    (
        "weeding",
        "weeding",
        "Weeding",
        "ಕಳೆ ಕೀಳುವುದು",
        "निराई",
        0,
        False,
        None,
        ["weeding"],
        ["sickle"],
        "Use gloves when handling thorny weeds.",
        "ಮುಳ್ಳಿನ ಕಳೆ ಕೀಳುವಾಗ ಕೈಗವಸು ಬಳಸಿ.",
        "कांटेदार खरपतवार के लिए दस्ताने पहनें।",
    ),
    (
        "spraying",
        "spraying",
        "Spraying",
        "ಸಿಂಪಡಣೆ",
        "छिड़काव",
        1,
        False,
        None,
        ["spraying"],
        ["sprayer"],
        "Wear mask and goggles during Bordeaux/pesticide spray.",
        "ಔಷಧಿ ಸಿಂಪಡಿಸುವಾಗ ಮಾಸ್ಕ್ ಮತ್ತು ಕನ್ನಡಕ ಧರಿಸಿ.",
        "छिड़काव के समय मास्क और चश्मा जरूर पहनें।",
    ),
    (
        "irrigation",
        "irrigation",
        "Irrigation",
        "ನೀರಾವರಿ",
        "सिंचाई",
        0,
        False,
        None,
        ["irrigation"],
        ["water_pump"],
        "Check pump earthing before switching on power.",
        "ಪಂಪ್ ಆನ್ ಮಾಡುವ ಮೊದಲು ವೈರ್ ಪರಿಶೀಲಿಸಿ.",
        "पंप चालू करने से पहले तार की जांच करें।",
    ),
    (
        "harvesting",
        "harvesting",
        "Harvesting",
        "ಕೊಯ್ಲು",
        "कटाई",
        0,
        False,
        None,
        ["harvesting"],
        ["sickle"],
        "Handle sharp sickles carefully.",
        "ಹರಿತವಾದ ಕುಡುಗೋಲು ಜಾಗರೂಕತೆಯಿಂದ ಬಳಸಿ.",
        "तेज दरांती सावधानी से इस्तेमाल करें।",
    ),
    (
        "areca_climbing",
        "areca_climbing",
        "Areca Climbing",
        "ಅಡಿಕೆ ಕೊಯ್ಲು (ಮರ ಹತ್ತುವುದು)",
        "सुपारी तुड़ाई (चढ़ाई)",
        2,
        False,
        None,
        ["areca_climbing"],
        ["ladder"],
        "Never climb wet/slippery palms without safety harness.",
        "ಮಳೆ ಅಥವಾ ಜಾರುವ ಮರಕ್ಕೆ ಸುರಕ್ಷತಾ ಬೆಲ್ಟ್ ಇಲ್ಲದೆ ಹತ್ತಬೇಡಿ.",
        "गीले पेड़ पर बिना सेफ्टी बेल्ट न चढ़ें।",
    ),
    (
        "rubber_tapping",
        "rubber_tapping",
        "Rubber Tapping",
        "ರಬ್ಬರ್ ಟ್ಯಾಪಿಂಗ್",
        "रबर टैपिंग",
        1,
        False,
        None,
        ["rubber_tapping"],
        [],
        "Early morning tapping; keep knife sharp and guarded.",
        "ಮುಂಜಾನೆ ಟ್ಯಾಪಿಂಗ್ ಮಾಡಿ; ಚಾಕು ಸುರಕ್ಷಿತವಾಗಿ ಬಳಸಿ.",
        "सुबह जल्दी टैपिंग करें; चाकू सुरक्षित रखें।",
    ),
    (
        "tractor_driving",
        "tractor_driving",
        "Tractor Work",
        "ಟ್ರ್ಯಾಕ್ಟರ್ ಕೆಲಸ",
        "ट्रैक्टर कार्य",
        2,
        True,
        "LMV-TRACTOR",
        ["tractor_operation"],
        ["tractor"],
        "Valid tractor driving licence mandatory.",
        "ಮಾನ್ಯವಾದ ಟ್ರ್ಯಾಕ್ಟರ್ ಚಾಲನಾ ಪರವಾನಗಿ ಕಡ್ಡಾಯ.",
        "वैध ट्रैक्टर ड्राइविंग लाइसेंस अनिवार्य है।",
    ),
    (
        "packing",
        "packing",
        "Packing & Drying",
        "ಒಣಗಿಸುವಿಕೆ ಮತ್ತು ಪ್ಯಾಕಿಂಗ್",
        "सुखाना और पैकिंग",
        0,
        False,
        None,
        ["packing"],
        [],
        "Lift heavy sacks with bent knees.",
        "ಭಾರವಾದ ಚೀಲ ಎತ್ತುವಾಗ ಬೆನ್ನು ನೇರವಾಗಿಡಿ.",
        "भारी बोरी उठाते समय कमर सीधी रखें।",
    ),
    (
        "repair",
        "repair",
        "Tool Repair",
        "ಯಂತ್ರ ದುರಸ್ತಿ",
        "मशीन मरम्मत",
        1,
        False,
        None,
        ["repair"],
        [],
        "Disconnect spark plug/power before repair.",
        "ದುರಸ್ತಿ ಮೊದಲು ಎಂಜಿನ್ ಆಫ್ ಮಾಡಿ.",
        "मरम्मत से पहले इंजन बंद करें।",
    ),
]

WORKER_NAMES = [
    "Ramesh Gowda", "Savitha Rai", "Mahesh Poojary", "Kavitha Bhat", "Suresh Naik",
    "Lakshmi Shetty", "Ganesh Acharya", "Prakash Alva", "Deepa Hegde", "Harish Kulal",
    "Suma Kamath", "Venkatesh Rao", "Meenakshi Amin", "Dinesh Bangera", "Usha Shenoy",
    "Ravi Salian", "Geetha Prabhu", "Nagesh Bhandary", "Anitha Mendon", "Kiran Kotian",
    "Shobha Suvarna", "Mohan Karkera", "Rekha Pinto", "Santhosh D'Souza", "Vanitha Poojari",
    "Raghuveer Shetty", "Padma Naik", "Ashok Gowda", "Nirmala Rai", "Manjunath Bhat",
    "Seema Acharya", "Jagadish Alva", "Bharathi Hegde", "Vinayak Kulal", "Pushpa Kamath",
    "Raghavendra Rao", "Mamatha Amin", "Pradeep Bangera", "Veena Shenoy", "Chethan Salian",
    "Shanta Prabhu", "Nithin Bhandary", "Roopa Kotian", "Sandeep Suvarna", "Latha Gowda",
]

FARMER_NAMES = [
    "Subrahmanya Bhat", "Krishnamurthy Rai", "Narayana Gowda", "Shankara Hegde",
    "Devaki Alva", "Madhava Acharya", "Vishwanath Shetty", "Rukmini Prabhu",
    "Prabhakara Kamath", "Chandrashekara Rao", "Sudhakara Poojary", "Lakshman Naik",
]


def seed_database(db: Session) -> dict:
    """Populate reference catalogue and Sullia/Dakshina Kannada demo dataset idempotently."""
    if db.scalars(select(Crop).limit(1)).first() is not None:
        return {"already_seeded": True}

    rng = random.Random(586)  # Deterministic seed for BCS586 viva/testing

    # 1. Default Matching Config
    db.add(
        MatchingConfig(
            name="default",
            weights_json={
                "skill": 30,
                "experience": 20,
                "distance": 15,
                "availability": 10,
                "wage": 10,
                "equipment": 10,
                "reliability": 5,
            },
        )
    )

    # 2. Locations
    locations: list[Location] = []
    for village, taluk, lat, lng, kn, hi in LOCATIONS_DATA:
        loc = Location(village=village, taluk=taluk, lat=lat, lng=lng, name_kn=kn, name_hi=hi)
        db.add(loc)
        locations.append(loc)

    # 3. Crops, Skills, Equipment
    crops_by_code: dict[str, Crop] = {}
    for code, icon, en, kn, hi in CROPS_DATA:
        c = Crop(code=code, icon_key=icon, name_en=en, name_kn=kn, name_hi=hi)
        db.add(c)
        crops_by_code[code] = c

    skills_by_code: dict[str, Skill] = {}
    for code, icon, en, kn, hi in SKILLS_DATA:
        s = Skill(code=code, icon_key=icon, name_en=en, name_kn=kn, name_hi=hi)
        db.add(s)
        skills_by_code[code] = s

    equip_by_code: dict[str, EquipmentType] = {}
    for code, icon, en, kn, hi, req_lic, lic_type in EQUIPMENT_DATA:
        e = EquipmentType(
            code=code,
            icon_key=icon,
            name_en=en,
            name_kn=kn,
            name_hi=hi,
            requires_operator_license=req_lic,
            license_type=lic_type,
        )
        db.add(e)
        equip_by_code[code] = e

    db.flush()

    # 4. Tasks & links
    tasks_by_code: dict[str, Task] = {}
    for (
        code, icon, en, kn, hi, min_exp, req_lic, lic_type,
        req_skills, req_equips, saf_en, saf_kn, saf_hi
    ) in TASKS_DATA:
        t = Task(
            code=code,
            icon_key=icon,
            name_en=en,
            name_kn=kn,
            name_hi=hi,
            default_min_experience_years=min_exp,
            requires_license=req_lic,
            required_license_type=lic_type,
            safety_note_en=saf_en,
            safety_note_kn=saf_kn,
            safety_note_hi=saf_hi,
        )
        db.add(t)
        db.flush()
        tasks_by_code[code] = t

        for sc in req_skills:
            db.add(
                TaskRequiredSkill(
                    task_id=t.id,
                    skill_id=skills_by_code[sc].id,
                    is_mandatory=True,
                    min_years_experience=min_exp,
                )
            )
        for ec in req_equips:
            db.add(
                TaskEquipmentRequirement(
                    task_id=t.id,
                    equipment_type_id=equip_by_code[ec].id,
                    is_mandatory=(code == "tractor_driving"),
                    requires_operator=True,
                )
            )

    # Map tasks to crops
    crop_task_map = {
        "arecanut": ["areca_climbing", "spraying", "weeding", "irrigation", "packing", "harvesting"],
        "coconut": ["areca_climbing", "harvesting", "irrigation", "weeding"],
        "paddy": ["ploughing", "sowing", "transplanting", "weeding", "harvesting", "tractor_driving"],
        "rubber": ["rubber_tapping", "weeding", "spraying"],
        "pepper": ["harvesting", "spraying", "weeding", "packing"],
        "banana": ["ploughing", "irrigation", "weeding", "harvesting"],
        "cashew": ["weeding", "harvesting", "packing"],
        "sugarcane": ["ploughing", "irrigation", "harvesting", "tractor_driving"],
        "vegetables": ["sowing", "weeding", "irrigation", "harvesting", "spraying"],
        "coffee": ["weeding", "spraying", "harvesting", "packing"],
    }
    for crop_code, t_codes in crop_task_map.items():
        for tc in t_codes:
            db.add(CropTask(crop_id=crops_by_code[crop_code].id, task_id=tasks_by_code[tc].id))

    # 5. Admin User
    admin = User(
        phone="9999999999",
        full_name="KVGCE Demo Admin",
        phone_verified=True,
        preferred_lang="en",
        low_literacy_mode=False,
        auto_read=False,
        location_consent=True,
        data_consent=True,
        consent_at=utcnow(),
        is_simulated=True,
    )
    db.add(admin)
    db.flush()
    db.add(UserRole(user_id=admin.id, role="admin"))

    # 6. Seed 45 Workers (including 5 equipment operators/providers and 4 mukadams)
    worker_users: list[User] = []
    skill_codes = list(skills_by_code.keys())
    today = date.today()

    for idx, name in enumerate(WORKER_NAMES):
        phone = f"910000{idx + 1:04d}"
        loc = locations[idx % len(locations)]
        is_provider = idx < 6  # First 6 workers also provide equipment or tractor operation
        is_mukadam = idx in {0, 7, 14, 21}

        u = User(
            phone=phone,
            full_name=name,
            avatar_icon="tractor" if is_provider else "worker",
            phone_verified=(idx % 8 != 0),
            preferred_lang="kn",
            low_literacy_mode=True,
            auto_read=True,
            location_consent=True,
            data_consent=True,
            consent_at=utcnow(),
            is_simulated=True,
        )
        db.add(u)
        db.flush()
        db.add(UserRole(user_id=u.id, role="worker"))
        if is_provider:
            db.add(UserRole(user_id=u.id, role="provider"))

        wp = WorkerProfile(
            user_id=u.id,
            location_id=loc.id,
            max_travel_km=float(rng.choice([10, 15, 20, 30, 40])),
            preferred_wage_min=rng.choice([450, 500, 550, 600]),
            preferred_wage_max=rng.choice([700, 800, 900, 1000]),
            years_experience_total=rng.randint(1, 14),
            is_mukadam=is_mukadam,
            rating_avg=round(rng.uniform(4.0, 5.0), 1),
            rating_count=rng.randint(2, 24),
            attendance_rate=round(rng.uniform(0.85, 1.0), 2),
        )
        db.add(wp)
        db.flush()

        # Assign 2-4 realistic skills
        chosen_skills = rng.sample(skill_codes, k=rng.randint(2, 4))
        if idx < 10 and "transplanting" not in chosen_skills:
            chosen_skills.append("transplanting")
        if idx in {0, 1, 2} and "tractor_operation" not in chosen_skills:
            chosen_skills.append("tractor_operation")
        if idx in {3, 4, 5, 6} and "areca_climbing" not in chosen_skills:
            chosen_skills.append("areca_climbing")

        for sc in chosen_skills:
            db.add(
                WorkerSkill(
                    worker_id=wp.id,
                    skill_id=skills_by_code[sc].id,
                    years_experience=rng.randint(1, 8),
                )
            )

        # Equipment operating ability vs ownership (never conflated!)
        if idx in {0, 1, 2}:
            db.add(
                WorkerEquipmentAbility(
                    worker_id=wp.id,
                    equipment_type_id=equip_by_code["tractor"].id,
                    can_operate=True,
                    license_type="LMV-TRACTOR",
                    years_operating=rng.randint(3, 10),
                )
            )
        if idx in {2, 3, 4, 5}:
            db.add(
                WorkerEquipmentAbility(
                    worker_id=wp.id,
                    equipment_type_id=equip_by_code["sprayer"].id,
                    can_operate=True,
                    years_operating=rng.randint(2, 7),
                )
            )
        if idx in {0, 4, 5}:
            db.add(
                WorkerEquipmentAbility(
                    worker_id=wp.id,
                    equipment_type_id=equip_by_code["power_tiller"].id,
                    can_operate=True,
                    years_operating=rng.randint(2, 6),
                )
            )

        if is_provider:
            owned_code = ["tractor", "sprayer", "power_tiller", "water_pump", "ladder", "tractor"][idx]
            db.add(
                WorkerEquipmentOwnership(
                    owner_user_id=u.id,
                    equipment_type_id=equip_by_code[owned_code].id,
                    owns_or_has_access=True,
                    is_available_for_rent=True,
                    with_operator=(idx in {0, 1, 2}),
                    daily_rent_inr=1200 if owned_code == "tractor" else 450,
                )
            )

        # Availability for the next 30 days
        db.add(
            WorkerAvailability(
                worker_id=wp.id,
                start_date=today - timedelta(days=2),
                end_date=today + timedelta(days=30),
                weekly_days=[0, 1, 2, 3, 4, 5, 6],
                is_available=True,
            )
        )

        if is_mukadam:
            grp = Group(
                leader_user_id=u.id,
                name=f"{name.split()[0]}'s Sullia Team",
                member_count=5,
                primary_skill_codes=["transplanting", "weeding", "harvesting"],
                is_simulated=True,
            )
            db.add(grp)
            db.flush()
            for m in range(5):
                db.add(
                    GroupMember(
                        group_id=grp.id,
                        member_name=f"Team Member {m + 1}",
                        role_tag="worker",
                    )
                )

        worker_users.append(u)

    # 7. Seed 12 Farmers (some also hold provider role)
    farmer_users: list[User] = []
    for idx, name in enumerate(FARMER_NAMES):
        phone = f"920000{idx + 1:04d}"
        loc = locations[idx % len(locations)]
        u = User(
            phone=phone,
            full_name=name,
            avatar_icon="farmer",
            phone_verified=True,
            preferred_lang="kn",
            low_literacy_mode=True,
            auto_read=True,
            location_consent=True,
            data_consent=True,
            consent_at=utcnow(),
            is_simulated=True,
        )
        db.add(u)
        db.flush()
        db.add(UserRole(user_id=u.id, role="farmer"))
        if idx < 2:
            db.add(UserRole(user_id=u.id, role="provider"))
            db.add(
                WorkerEquipmentOwnership(
                    owner_user_id=u.id,
                    equipment_type_id=equip_by_code["power_tiller" if idx == 0 else "water_pump"].id,
                    owns_or_has_access=True,
                    is_available_for_rent=True,
                    with_operator=False,
                    daily_rent_inr=600,
                )
            )
        db.add(
            FarmerProfile(
                user_id=u.id,
                location_id=loc.id,
                farm_size_acres=round(rng.uniform(1.5, 12.0), 1),
                primary_crops=rng.sample(["arecanut", "coconut", "paddy", "rubber", "pepper"], k=2),
            )
        )
        farmer_users.append(u)

    db.flush()

    # 8. Seed 28 Jobs across Sullia crops & tasks
    sample_scenarios = [
        ("paddy", "transplanting", 5, 600, 1, "farmer_provides", None),
        ("arecanut", "areca_climbing", 2, 950, 2, "worker_brings", "ladder"),
        ("arecanut", "spraying", 3, 750, 1, "either", "sprayer"),
        ("paddy", "tractor_driving", 1, 1200, 0, "worker_brings", "tractor"),
        ("coconut", "harvesting", 2, 850, 3, "farmer_provides", "sickle"),
        ("rubber", "rubber_tapping", 2, 700, 1, "farmer_provides", None),
        ("pepper", "harvesting", 4, 600, 2, "farmer_provides", None),
    ]
    seeded_jobs: list[Job] = []
    for idx in range(28):
        farmer = farmer_users[idx % len(farmer_users)]
        fp = db.scalars(select(FarmerProfile).where(FarmerProfile.user_id == farmer.id)).first()
        loc_id = fp.location_id if fp and fp.location_id else locations[0].id
        crop_code, task_code, cnt, wage, offset_days, eq_arr, eq_code = sample_scenarios[
            idx % len(sample_scenarios)
        ]
        start_d = today + timedelta(days=offset_days + (idx // 7))
        end_d = start_d + timedelta(days=(1 if idx % 3 == 0 else 0))
        job = Job(
            farmer_user_id=farmer.id,
            crop_id=crops_by_code[crop_code].id,
            task_id=tasks_by_code[task_code].id,
            location_id=loc_id,
            start_date=start_d,
            end_date=end_d,
            hours_per_day=8,
            wage_type="daily",
            wage_amount=wage,
            workers_needed=cnt,
            max_distance_km=25.0,
            food_provided=(idx % 2 == 0),
            accommodation_provided=False,
            status="completed" if idx < 3 else ("confirmed" if idx < 6 else "open"),
            is_simulated=True,
        )
        db.add(job)
        db.flush()

        # Copy task required skills to job requirements
        req_skills = db.scalars(
            select(TaskRequiredSkill).where(TaskRequiredSkill.task_id == tasks_by_code[task_code].id)
        ).all()
        for rs in req_skills:
            db.add(
                JobRequirement(
                    job_id=job.id,
                    skill_id=rs.skill_id,
                    is_mandatory=rs.is_mandatory,
                    min_years_experience=rs.min_years_experience,
                    required_license_type=tasks_by_code[task_code].required_license_type,
                )
            )
        if eq_code:
            db.add(
                JobEquipmentArrangement(
                    job_id=job.id,
                    equipment_type_id=equip_by_code[eq_code].id,
                    arrangement=eq_arr,
                    needs_operator=True,
                )
            )
        seeded_jobs.append(job)

    # 9. Seed sample confirmed & completed bookings + attendance + wages for demo dashboards
    for idx in range(6):
        job = seeded_jobs[idx]
        worker = worker_users[idx]
        is_done = idx < 3
        bk = Booking(
            job_id=job.id,
            farmer_user_id=job.farmer_user_id,
            status="completed" if is_done else "confirmed",
            workers_confirmed=1,
            workers_needed=job.workers_needed,
            exact_location_shared=True,
        )
        db.add(bk)
        db.flush()
        bw = BookingWorker(
            booking_id=bk.id,
            worker_user_id=worker.id,
            headcount=1,
            agreed_wage=job.wage_amount,
            status="completed" if is_done else "confirmed",
        )
        db.add(bw)
        db.flush()
        db.add(
            Application(
                job_id=job.id,
                worker_user_id=worker.id,
                initiated_by="worker",
                status="confirmed",
                headcount=1,
            )
        )
        if is_done:
            db.add(
                Attendance(
                    booking_id=bk.id,
                    booking_worker_id=bw.id,
                    worker_user_id=worker.id,
                    work_date=job.start_date,
                    status="present",
                    marked_by_user_id=job.farmer_user_id,
                    marked_by_role="farmer",
                )
            )
            wr = WageRecord(
                booking_id=bk.id,
                worker_user_id=worker.id,
                farmer_user_id=job.farmer_user_id,
                agreed_wage=job.wage_amount,
                days_worked=1.0,
                advance_paid=0,
                total_due=job.wage_amount,
            )
            db.add(wr)
            db.flush()
            db.add(
                PaymentStatus(
                    wage_record_id=wr.id,
                    status="paid" if idx == 0 else "unpaid",
                    payment_method_note="upi" if idx == 0 else "cash",
                    paid_at=utcnow() if idx == 0 else None,
                    recorded_by_user_id=job.farmer_user_id if idx == 0 else None,
                )
            )

    db.add(
        Notification(
            user_id=worker_users[0].id,
            title_key="notif.job_invite.title",
            body_key="notif.job_invite.body",
            params_json={"crop": "paddy", "wage": 600},
            is_important=True,
        )
    )

    db.commit()
    return {
        "already_seeded": False,
        "workers": len(worker_users),
        "farmers": len(farmer_users),
        "jobs": len(seeded_jobs),
    }


def main() -> None:
    db = SessionLocal()
    try:
        res = seed_database(db)
        print(f"Seed result: {res}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
