from input import get_input
from routines import create_empty_routine, scan_routines
from scraper import scrape_routine

def main():
    while True:
        choice = get_input()
        if choice == "1":
            data = scan_routines()
            scrape_routine(data)
            break
        elif choice == "2":
            create_empty_routine()
            break
        elif choice == "3":
            print("Exiting...")
            break
        else:
            print("Invalid choice")




if __name__ == "__main__":
    main()