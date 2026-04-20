"""Generate script.json with 100 unique Answer Short Question items (no duplicates)."""
import json

BASE_OID = 0x602229079e5ba4f0a9938500

# (short_name_slug, question_text, acceptable_answers)
QUESTIONS = [
    ("First Letter", "What is the first letter of the alphabet?", ["A"]),
    ("Celestial Study", "Who specializes in the study of celestial bodies?", ["Astronomer", "Stargazer"]),
    ("Bees Produce", "What do bees produce?", ["Honey", "Nectar"]),
    ("France Capital", "What is the capital of France?", ["Paris"]),
    ("Clothes Washing", "What do we call clothes that need washing?", ["Laundry", "Washing"]),
    ("Top Floor", "What is the top floor of a building often called?", ["Penthouse"]),
    ("Opposite Negative", "What is the opposite of negative?", ["Positive"]),
    ("Dispensing Medications", "Who is responsible for dispensing medications?", ["Pharmacist", "Chemist"]),
    ("Building Design", "Who designs buildings professionally?", ["Architect"]),
    ("Largest Planet", "What is the largest planet in our solar system?", ["Jupiter"]),
    ("Leap Year Days", "How many days are there in a leap year?", ["366", "Three hundred sixty-six"]),
    ("Blood Pump", "What organ pumps blood through the body?", ["Heart"]),
    ("Water Boiling C", "What is the boiling point of water in Celsius?", ["100", "One hundred"]),
    ("Largest Continent", "Which continent is the largest by land area?", ["Asia"]),
    ("Plant Study", "What is the study of plants called?", ["Botany", "Plant science"]),
    ("Japan Capital", "What is the capital of Japan?", ["Tokyo"]),
    ("UK Capital", "What is the capital of the United Kingdom?", ["London"]),
    ("Italy Capital", "What is the capital of Italy?", ["Rome"]),
    ("Spain Capital", "What is the capital of Spain?", ["Madrid"]),
    ("Germany Capital", "What is the capital of Germany?", ["Berlin"]),
    ("Canada Capital", "What is the capital of Canada?", ["Ottawa"]),
    ("Australia Capital", "What is the capital of Australia?", ["Canberra"]),
    ("Brazil Capital", "What is the capital of Brazil?", ["Brasilia"]),
    ("India Capital", "What is the capital of India?", ["New Delhi", "Delhi"]),
    ("China Capital", "What is the capital of China?", ["Beijing"]),
    ("Russia Capital", "What is the capital of Russia?", ["Moscow"]),
    ("Egypt Capital", "What is the capital of Egypt?", ["Cairo"]),
    ("South Africa Capital", "What is the capital of South Africa?", ["Pretoria", "Cape Town", "Bloemfontein"]),
    ("Argentina Capital", "What is the capital of Argentina?", ["Buenos Aires"]),
    ("Mexico Capital", "What is the capital of Mexico?", ["Mexico City"]),
    ("First Day Week", "What is the first day of the week?", ["Monday", "Sunday"]),
    ("Last Month Year", "What is the last month of the year?", ["December"]),
    ("Sixth Month", "What is the sixth month of the year?", ["June"]),
    ("Months In Year", "How many months are there in a year?", ["12", "Twelve"]),
    ("Hours In Day", "How many hours are there in a day?", ["24", "Twenty-four"]),
    ("Minutes In Hour", "How many minutes are there in one hour?", ["60", "Sixty"]),
    ("Seconds In Minute", "How many seconds are there in one minute?", ["60", "Sixty"]),
    ("Days In Week", "How many days are there in a week?", ["7", "Seven"]),
    ("Sides Triangle", "How many sides does a triangle have?", ["3", "Three"]),
    ("Sides Square", "How many sides does a square have?", ["4", "Four"]),
    ("Circle Degrees", "How many degrees are there in a full circle?", ["360", "Three hundred sixty"]),
    ("Right Angle", "How many degrees are in a right angle?", ["90", "Ninety"]),
    ("Smallest Prime", "What is the smallest prime number?", ["2", "Two"]),
    ("Sum Two Three", "What is two plus three?", ["5", "Five"]),
    ("Multiply Four Five", "What is four multiplied by five?", ["20", "Twenty"]),
    ("Earth Satellite", "What is the name of Earth's natural satellite?", ["Moon", "The Moon"]),
    ("Nearest Star Sun", "What is the nearest star to Earth?", ["Sun", "The Sun"]),
    ("Gas We Breathe", "What gas do humans breathe in for survival?", ["Oxygen"]),
    ("Gas Plants Release", "What gas do plants release during photosynthesis?", ["Oxygen"]),
    ("Gas Plants Take In", "What gas do plants take in from the air?", ["Carbon dioxide"]),
    ("Water Formula", "What is the chemical symbol for water?", ["H2O", "H two O"]),
    ("Gold Symbol", "What is the chemical symbol for gold?", ["Au"]),
    ("Iron Symbol", "What is the chemical symbol for iron?", ["Fe"]),
    ("Speed Of Sound", "Does sound travel faster in air or in water?", ["Water", "In water"]),
    ("Rainbow Colors", "How many colours are traditionally said to be in a rainbow?", ["7", "Seven"]),
    ("Tallest Mountain", "What is the highest mountain on Earth?", ["Mount Everest", "Everest"]),
    ("Deepest Ocean", "What is the largest ocean on Earth?", ["Pacific", "Pacific Ocean"]),
    ("Longest River", "What is often considered the longest river in the world?", ["Nile", "Amazon"]),
    ("Hottest Planet", "Which planet is the hottest in our solar system?", ["Venus"]),
    ("Red Planet", "Which planet is known as the Red Planet?", ["Mars"]),
    ("Ringed Planet", "Which planet has prominent rings?", ["Saturn"]),
    ("Smallest Planet", "Which planet is the smallest in our solar system?", ["Mercury"]),
    ("Earth Shape", "What shape is the Earth approximately?", ["Sphere", "Round", "Spherical"]),
    ("Human Bones Adult", "About how many bones are in an adult human body?", ["206", "Two hundred six"]),
    ("Largest Organ", "What is the largest organ of the human body?", ["Skin"]),
    ("Brain Part Thinking", "Which organ is mainly responsible for thinking?", ["Brain"]),
    ("Blood Cells", "What colour carries oxygen in blood?", ["Red blood cells", "Red"]),
    ("Digestion Start", "Where does digestion begin in the human body?", ["Mouth"]),
    ("Vitamin Sun", "Which vitamin does the skin produce with sunlight?", ["Vitamin D", "D"]),
    ("Fruit Banana Colour", "What colour is a ripe banana typically?", ["Yellow"]),
    ("Dairy Liquid", "What liquid do cows produce that we drink?", ["Milk"]),
    ("Bird Flightless", "Name a bird that cannot fly.", ["Penguin", "Ostrich", "Emu"]),
    ("Fastest Land Animal", "What is the fastest land animal?", ["Cheetah"]),
    ("Largest Mammal", "What is the largest mammal on Earth?", ["Blue whale", "Whale"]),
    ("Insect Legs", "How many legs does an insect typically have?", ["6", "Six"]),
    ("Bee Home", "What do bees live in?", ["Hive", "Beehive"]),
    ("Spider Legs", "How many legs does a spider have?", ["8", "Eight"]),
    ("Metal Liquid Room", "Which metal is liquid at room temperature?", ["Mercury"]),
    ("Hardest Natural", "What is the hardest natural substance on Earth?", ["Diamond"]),
    ("Paper Invented", "Where was paper invented?", ["China"]),
    ("Printing Press", "Who is credited with printing in Europe using movable type?", ["Gutenberg", "Johannes Gutenberg"]),
    ("Internet Protocol", "What does HTTP stand for in web addresses?", ["Hypertext Transfer Protocol"]),
    ("CPU Means", "What does CPU stand for?", ["Central Processing Unit"]),
    ("PDF Format", "What does PDF stand for?", ["Portable Document Format"]),
    ("USB Full", "What does USB stand for?", ["Universal Serial Bus"]),
    ("WiFi Meaning", "What does Wi-Fi allow devices to do?", ["Connect wirelessly", "Wireless internet"]),
    ("Binary Base", "What number system uses only zeros and ones?", ["Binary"]),
    ("Keyboard Shortcut Save", "What key combination often saves a document on Windows?", ["Ctrl S", "Control S"]),
    ("Email Symbol", "What symbol is commonly used in email addresses?", ["@", "At"]),
    ("Currency Euro", "What currency is used in many European Union countries?", ["Euro"]),
    ("Currency UK", "What is the currency of the United Kingdom?", ["Pound", "Sterling", "GBP"]),
    ("Currency Japan", "What is the currency of Japan?", ["Yen"]),
    ("Currency USA", "What is the currency of the United States?", ["Dollar", "USD"]),
    ("Olympic Rings", "How many rings are on the Olympic flag?", ["5", "Five"]),
    ("Football Teams", "How many players does each team have on the field in football?", ["11", "Eleven"]),
    ("Basketball Hoops", "How many points is a normal shot worth in basketball?", ["2", "Two"]),
    ("Chess Pieces Start", "How many pieces does each player start with in chess?", ["16", "Sixteen"]),
    ("Piano Keys Octave", "How many white keys are in one octave on a piano?", ["7", "Seven"]),
    ("String Guitar", "How many strings does a standard guitar have?", ["6", "Six"]),
    ("Shakespeare Nationality", "What nationality was William Shakespeare?", ["English", "British"]),
]


def main():
    questions = QUESTIONS[:100]
    assert len(questions) == 100, f"Need 100 questions, got {len(questions)}"
    records = []
    for i, (name, text, answers) in enumerate(questions, start=1):
        safe_name = name.replace("/", "-")
        audio_path = f"answershortquestion/{safe_name}.mp3"
        rec = {
            "_id": {"$oid": f"{BASE_OID + i:024x}"},
            "id": i,
            "name": safe_name,
            "role": 10,
            "text": text,
            "answer": answers,
            "audio_path": audio_path,
            "isReal": False,
        }
        records.append(rec)
    with open("script.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
    print(f"Wrote script.json with {len(records)} unique Answer Short Question items.")


if __name__ == "__main__":
    main()
