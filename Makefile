start: develop
	python src/main.py

scrape: develop
	@python -c "import sys; sys.path.append('src'); from routines import scan_routines; from scraper import scrape_routine; data = scan_routines(); scrape_routine(data) if data else print('No routines to scan')"

create-routine: develop
	@python -c "import sys; sys.path.append('src'); from routines import create_empty_routine; create_empty_routine()"


develop:
	@test -d venv || python3 -m venv venv
	@. venv/bin/activate && pip install -r dependencies/requirements.txt


