.PHONY: setup run test clean
setup:
	pip install -r research/requirements.txt
run:
	python3 research/run_all.py
test:
	pytest research/tests -q
clean:
	rm -rf research/results/* research/figures/* research/manifests/*
