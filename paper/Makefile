# Build the paper from committed artifacts. Usage (repo root): make paper
TECTONIC ?= ../.cache/tectonic/tectonic.exe

paper:
	python tables/make_tables.py
	python figures/make_figures.py
	$(TECTONIC) -X build

clean:
	rm -rf build *.pdf
