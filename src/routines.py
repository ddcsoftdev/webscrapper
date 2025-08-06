import os
import json

def create_empty_routine():
    print("Creating empty routine...")
    if not os.path.exists("routines"):
        os.makedirs("routines")
        
    routine_count = len(os.listdir("routines"))
    with open(os.path.join("routines", f"routine_{routine_count + 1}.json"), "w") as f:
        template = dict()
        template["name"] = f"routine_{routine_count + 1}"
        template["url"] = ""
        template["headers"] = dict()
        template["targeted"] = False
        
        target = dict()
        target["element_id"] = ""
        target["search_words"] = []
        target["full_sentence"] = False

        xpath = dict()
        xpath["activate"] = False
        xpath["xpath"] = ""
        
        template["xpath_search"] = xpath
    
        template["targets"] = []
        template["targets"].append(target)
        
        json.dump(template, f, indent=4)

    print(f"Empty routine created: routine_{routine_count + 1}.json")


def scan_routines():
    print("Scanning routines...")
    if not os.path.exists("routines"):
        print("No routines found")
        return []
    routines = []
    for file in os.listdir("routines"):
        if not file.endswith('.json'):
            continue
        try:
            with open(os.path.join("routines", file), "r") as f:
                content = f.read().strip()
                if not content:  # Skip empty files
                    print(f"Skipping empty file: {file}")
                    continue
                raw = json.loads(content)
                routine = raw  # Use the raw data directly
                routines.append(routine)
        except json.JSONDecodeError as e:
            print(f"Error reading {file}: {e}")
            continue
        except Exception as e:
            print(f"Unexpected error reading {file}: {e}")
            continue
    return routines


def main():
    print("Routines")