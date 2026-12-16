"""
Flood mitigation & response planner.

Turns the environmental readings and the risk level into a practical,
location-specific action plan:
  - what to do before the flood (mitigation & preparedness)
  - what to do while water is rising (response)
  - what to do after the water recedes (recovery)
  - which daily activities are fine, need caution, or should be avoided
  - a 24-hour action timeline, a go-bag checklist, and emergency contacts

The logic is rule-based and fully local (no external API).
"""

RISK_ORDER = ["LOW", "MEDIUM", "HIGH", "VERY HIGH"]

PRIORITY_NOW = "Do now"
PRIORITY_TODAY = "Within 24 hours"
PRIORITY_HABIT = "Good practice"


def _level_rank(level):
    try:
        return RISK_ORDER.index(str(level).upper())
    except ValueError:
        return 0


def _flags(rainfall, max_hourly, rain_probability, relative_lowland,
           river_distance, historical_events, hazard_index):
    """Boolean conditions that drive which advice is shown."""
    return {
        "heavy_rain": (rainfall is not None and rainfall >= 50),
        "intense_bursts": (max_hourly is not None and max_hourly >= 10),
        "rain_likely": (rain_probability is not None and rain_probability >= 60),
        "very_near_river": (river_distance is not None and river_distance <= 100),
        "near_river": (river_distance is not None and river_distance <= 250),
        "lowland": (relative_lowland is not None and relative_lowland >= 1.5),
        "flood_history": (historical_events is not None and historical_events >= 3),
        "high_hazard": (hazard_index is not None and hazard_index >= 60),
    }


def _drivers(flags, rainfall, max_hourly, rain_probability,
             relative_lowland, river_distance, historical_events, hazard_index):
    """Plain-language explanation of why this location is at risk."""
    out = []
    if flags["heavy_rain"]:
        out.append(("Heavy rain expected",
                    f"{rainfall} mm forecast in the next 24 hours, which is in the heavy-rain range."))
    if flags["intense_bursts"]:
        out.append(("Short, intense downpours",
                    f"Peaks of {max_hourly} mm in one hour can overwhelm street drains quickly."))
    if flags["rain_likely"] and not flags["heavy_rain"]:
        out.append(("Rain is likely",
                    f"Up to {rain_probability}% chance of rain during the forecast window."))
    if flags["near_river"]:
        out.append(("Close to a waterway",
                    f"The nearest river or canal is about {river_distance} m away; overflow reaches this area first."))
    if flags["lowland"]:
        out.append(("Lower than its surroundings",
                    f"The site sits about {relative_lowland} m below the surrounding area, so runoff collects here."))
    if flags["flood_history"]:
        out.append(("Floods here before",
                    f"{historical_events} past flood reports are recorded for this area."))
    if flags["high_hazard"]:
        out.append(("High regional hazard index",
                    f"The 2023 hazard index for this area is {round(hazard_index, 1)}/100."))
    if not out:
        out.append(("No strong risk driver today",
                    "Rainfall, terrain and waterway distance are all within normal ranges."))
    return out


def _item(icon, title, detail, priority):
    return {"icon": icon, "title": title, "detail": detail, "priority": priority}


def _before(rank, f):
    items = []
    if f["heavy_rain"] or f["intense_bursts"] or rank >= 2:
        items.append(_item("🧹", "Clear drains and gutters",
                           "Remove leaves and rubbish from the drain in front of your house, roof gutters and nearby culverts before the rain starts.",
                           PRIORITY_NOW))
    if rank >= 2 or f["lowland"]:
        items.append(_item("📦", "Move valuables up",
                           "Put electronics, documents, medicine and food on shelves or the upper floor. Use sealed plastic boxes for papers.",
                           PRIORITY_NOW))
    if f["near_river"]:
        items.append(_item("🧱", "Prepare sandbags at entrances",
                           "Place sandbags or water barriers at the doorway and low openings facing the river or canal.",
                           PRIORITY_NOW if rank >= 2 else PRIORITY_TODAY))
    if rank >= 2:
        items.append(_item("🚗", "Park vehicles on higher ground",
                           "Move cars and motorbikes to a higher street, a multi-storey car park or a raised spot before water arrives.",
                           PRIORITY_NOW))
        items.append(_item("🎒", "Pack the go-bag",
                           "Get the emergency bag ready by the door (see the checklist tab) and charge phones and power banks.",
                           PRIORITY_NOW))
        items.append(_item("🗺️", "Agree on an evacuation route",
                           "Decide with your household where to go (a relative's house, mosque, school or official shelter on higher ground) and how to get there.",
                           PRIORITY_TODAY))
    if rank >= 1:
        items.append(_item("📲", "Follow official alerts",
                           "Turn on notifications from the InfoBMKG app and check Pantau Banjir Jakarta or the JAKI app for floodgate (pintu air) levels.",
                           PRIORITY_TODAY))
        items.append(_item("💬", "Check in with neighbours",
                           "Share updates in the RT/RW group and note elderly, disabled or bedridden neighbours who will need help to move.",
                           PRIORITY_TODAY))
    items.append(_item("🌱", "Build water catchments",
                       "Biopori holes and infiltration wells (sumur resapan) in the yard let rain soak into the ground instead of running into the street.",
                       PRIORITY_HABIT))
    items.append(_item("🔌", "Raise power sockets",
                       "When renovating, mount sockets and the meter box at least 1.5 m above the floor, especially in a house that has flooded before.",
                       PRIORITY_HABIT))
    items.append(_item("🚯", "Keep rivers and drains free of rubbish",
                       "Join community clean-ups (kerja bakti) and never dump rubbish into canals; blocked channels are a major cause of local flooding.",
                       PRIORITY_HABIT))
    if f["flood_history"] or f["high_hazard"]:
        items.append(_item("🛡️", "Consider flood insurance",
                           "Check whether your home or vehicle policy covers flood damage; many standard policies need a flood rider.",
                           PRIORITY_HABIT))
    return items


def _during(rank, f):
    items = [
        _item("⚡", "Switch off the electricity",
              "Turn off the main breaker as soon as water starts entering the house. Never touch switches or cables with wet hands or while standing in water.",
              PRIORITY_NOW),
        _item("🔥", "Turn off the gas",
              "Close the LPG cylinder valve and unplug the regulator so no gas leaks if the stove tips over.",
              PRIORITY_NOW),
        _item("🚫", "Stay out of moving water",
              "15 cm of flowing water can knock you over and 30 cm can float a car. Do not walk, ride or drive through it.",
              PRIORITY_NOW),
        _item("👶", "Keep children away from floodwater",
              "Floodwater carries sewage, sharp debris and live current from fallen cables. Children should not play in it.",
              PRIORITY_NOW),
        _item("🏃", "Evacuate early when told",
              "If the RT/RW, BPBD or the floodgate status says to leave, go right away. Moving in daylight with shallow water is far safer than waiting.",
              PRIORITY_NOW),
        _item("📞", "Call 112 if trapped",
              "If you cannot leave safely, move to the highest floor or roof, call 112, and make yourself visible with a light or brightly coloured cloth.",
              PRIORITY_NOW),
    ]
    if f["very_near_river"] or (f["near_river"] and rank >= 2):
        items.insert(4, _item("🌊", "Watch the river level",
                              "Being this close to the waterway, check the river every hour. If it is near the top of the bank, start moving people and valuables out.",
                              PRIORITY_NOW))
    return items


def _after():
    return [
        _item("🔍", "Check before you go back in",
              "Wait for the all-clear. Look for cracks, sagging ceilings and smell of gas before entering, and keep the power off until an electrician checks it.",
              PRIORITY_NOW),
        _item("📸", "Photograph the damage",
              "Take photos and videos of damaged rooms and belongings before cleaning, for insurance claims and government aid data.",
              PRIORITY_NOW),
        _item("🧴", "Clean and disinfect",
              "Wear rubber boots and gloves. Scrub floors, walls and furniture with soap, then a diluted bleach solution, and keep windows open to dry the house.",
              PRIORITY_TODAY),
        _item("🥫", "Throw out contaminated food and water",
              "Discard anything that touched floodwater, including sealed food that is not in cans. Drink only bottled or boiled water until the supply is confirmed safe.",
              PRIORITY_TODAY),
        _item("🩺", "Watch for leptospirosis and diarrhoea",
              "See a doctor if anyone gets sudden fever, headache or calf pain within two weeks of wading in floodwater, or persistent diarrhoea.",
              PRIORITY_TODAY),
        _item("🦟", "Prevent dengue",
              "Empty and scrub containers, tyres and pots holding leftover water (3M Plus), because mosquitoes breed there within a week.",
              PRIORITY_TODAY),
    ]


def _activities(rank, f):
    """Each activity: status is 'ok', 'caution' or 'avoid'."""
    wet = f["rain_likely"] or f["heavy_rain"] or f["intense_bursts"]

    def pick(ok_at_most, caution_at_most):
        if rank <= ok_at_most:
            return "ok"
        if rank <= caution_at_most:
            return "caution"
        return "avoid"

    acts = []

    status = pick(0, 1)
    acts.append(("🛵", "Commuting by motorbike", status, {
        "ok": "Normal riding; bring a raincoat just in case.",
        "caution": "Leave earlier, avoid underpasses and known flooding streets, and check traffic apps for waterlogged roads.",
        "avoid": "Postpone the trip or work from home if you can. Waterlogged roads stall engines and hide open drains.",
    }[status]))

    status = "ok" if rank <= 2 else "caution"
    acts.append(("🚇", "Travel by KRL, MRT or TransJakarta", status, {
        "ok": "Rail and busway are usually the most reliable option on rainy days. Check service updates before leaving.",
        "caution": "Some routes may be cut or diverted. Check official service accounts before you leave home.",
    }[status]))

    status = pick(0, 1)
    if wet and status == "ok":
        status = "caution"
    acts.append(("🏃", "Outdoor exercise and jogging", status, {
        "ok": "Fine to go; early morning is usually driest.",
        "caution": "Exercise indoors or keep it short, and stop at the first sign of lightning.",
        "avoid": "Exercise indoors today.",
    }[status]))

    status = pick(0, 1)
    acts.append(("🎪", "Outdoor events and gatherings", status, {
        "ok": "Go ahead, with a plan B for rain.",
        "caution": "Have a covered venue ready and avoid low-lying parks or riverside spaces.",
        "avoid": "Postpone or move indoors to a venue on higher ground.",
    }[status]))

    status = "avoid" if (f["near_river"] and rank >= 1) or rank >= 2 else ("caution" if wet else "ok")
    acts.append(("🌉", "Visiting riverbanks and canals", status, {
        "ok": "Fine, but stay off slippery embankments.",
        "caution": "Water can rise fast after upstream rain (banjir kiriman). Keep your distance.",
        "avoid": "Stay away. Banks can collapse and water rises with little warning.",
    }[status]))

    status = "ok" if rank == 0 or (rank == 1 and not wet) else ("caution" if rank <= 2 else "avoid")
    acts.append(("🎒", "Children walking to school", status, {
        "ok": "Normal routine.",
        "caution": "Accompany younger children and pick a route that avoids flooded spots. Check for school closures.",
        "avoid": "Keep children home unless the school confirms it is open and the route is dry.",
    }[status]))

    status = "ok" if rank <= 1 else "avoid"
    acts.append(("🧹", "Cleaning drains (kerja bakti)", status, {
        "ok": "Good day for it. Clearing drains before heavy rain is the most useful thing a neighbourhood can do.",
        "avoid": "Too late to do safely once heavy rain or rising water starts. Do it after the water recedes.",
    }[status]))

    status = "ok" if rank <= 1 else "caution"
    acts.append(("🛒", "Stocking up on supplies", status, {
        "ok": "Keep a normal stock of drinking water, instant food and medicine.",
        "caution": "Buy 3 days of drinking water, ready-to-eat food, medicine and batteries now, before shops close or roads flood.",
    }[status]))

    return [
        {"icon": i, "activity": a, "status": s, "advice": adv}
        for i, a, s, adv in acts
    ]


def _timeline(rank, f):
    """A genuine sequence: what to do, in order, over the next 24 hours."""
    if rank <= 0:
        return [
            ("Today", "Use the dry weather to clear the drain in front of your house and check roof gutters."),
            ("This week", "Check that your go-bag is packed and emergency numbers are saved on every phone."),
            ("When rain returns", "Re-check this page; risk changes with each new forecast."),
        ]
    steps = [
        ("Now", "Charge phones and power banks, clear drains, and move valuables off the floor."),
        ("Before the rain peaks", "Park vehicles on higher ground, put the go-bag by the door, and check floodgate (pintu air) status."),
        ("If water reaches the street", "Switch off electricity and gas, move family members to the upper floor or leave for your agreed shelter."),
        ("After the water recedes", "Wait for the all-clear, document damage, then clean and disinfect with boots and gloves on."),
    ]
    if f["near_river"]:
        steps.insert(2, ("Every hour during rain", "Check the river level. Start evacuating vulnerable family members if it nears the top of the bank."))
    return steps


GO_BAG = [
    "Copies of ID (KTP, KK), certificates and insurance papers in a waterproof bag",
    "Drinking water and ready-to-eat food for 3 days",
    "Personal medicine, a first-aid kit and masks",
    "Flashlight, spare batteries and a whistle",
    "Charged phone, power bank and cable",
    "Cash in small notes",
    "Change of clothes, raincoat and sandals or boots",
    "Baby, elderly or pet supplies if needed",
]

EMERGENCY_CONTACTS = [
    ("112", "Emergency call centre (all emergencies)"),
    ("113", "Fire and rescue (Damkar)"),
    ("115", "Search and rescue (Basarnas)"),
    ("119", "Ambulance"),
    ("110", "Police"),
]

STATUS_COPY = {
    "LOW": {
        "headline": "Low risk today",
        "summary": "No flooding is expected under the current forecast. A good window for maintenance and preparation.",
    },
    "MEDIUM": {
        "headline": "Stay alert",
        "summary": "Puddling and drain overflow are possible if rain intensifies. Prepare now so you are not caught off guard.",
    },
    "HIGH": {
        "headline": "Prepare for flooding",
        "summary": "Conditions favour local flooding. Protect your belongings and be ready to move.",
    },
    "VERY HIGH": {
        "headline": "Act now",
        "summary": "Flooding is likely. Finish preparations now and be ready to evacuate when instructed.",
    },
}


def build_mitigation_plan(
    risk_level,
    rainfall=None,
    max_hourly_rainfall=None,
    rain_probability=None,
    relative_lowland=None,
    river_distance=None,
    historical_events=None,
    hazard_index=None,
):
    """Return a structured mitigation & response plan for the location."""
    level = str(risk_level).upper() if risk_level else "LOW"
    if level not in RISK_ORDER:
        level = "LOW"
    rank = _level_rank(level)

    f = _flags(rainfall, max_hourly_rainfall, rain_probability,
               relative_lowland, river_distance, historical_events, hazard_index)

    return {
        "level": level,
        "headline": STATUS_COPY[level]["headline"],
        "summary": STATUS_COPY[level]["summary"],
        "drivers": _drivers(f, rainfall, max_hourly_rainfall, rain_probability,
                            relative_lowland, river_distance, historical_events, hazard_index),
        "before": _before(rank, f),
        "during": _during(rank, f),
        "after": _after(),
        "activities": _activities(rank, f),
        "timeline": _timeline(rank, f),
        "go_bag": GO_BAG,
        "contacts": EMERGENCY_CONTACTS,
    }
