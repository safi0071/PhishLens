.PHONY: setup run test clean paper
setup:
	pip install -r research/requirements.txt
run:
	python3 research/run_all.py
test:
	pytest research/tests -q
clean:
	rm -rf research/results/* research/figures/* research/manifests/*

paper:
	python3 research/paper/build_tables.py
	@command -v pdflatex >/dev/null 2>&1 || { \
	  echo ""; \
	  echo "ERROR: pdflatex not found. Tables in research/paper/tables/ are up to date,"; \
	  echo "but the PDF cannot be built. Install TeX Live (needs your password):"; \
	  echo "  sudo apt install -y texlive-latex-base texlive-latex-recommended \\"; \
	  echo "                     texlive-publishers texlive-fonts-recommended"; \
	  echo ""; exit 1; }
	cd research/paper && pdflatex -interaction=nonstopmode -halt-on-error main.tex
	cd research/paper && (bibtex main || true)
	cd research/paper && pdflatex -interaction=nonstopmode -halt-on-error main.tex
