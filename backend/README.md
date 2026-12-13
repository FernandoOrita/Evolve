
cd C:\dev\modernisation\Evolve\backend
python -m pytest --collect-only -q
python -m pytest --fixtures tests
python -m pytest -v -m "not integration"
python -m pytest -v -k "availability"
python -m pytest -v -k "TestScenarioEnonce"
python -m pytest -v "tests/unit/test_availability.py::TestScenarioEnonce::test_priya_exclue_car_licence_expiree"

Copy-Item data.seed.json data.json -Force
