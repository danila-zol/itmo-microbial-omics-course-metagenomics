.PHONY: all fetch reference simulate classify evaluate figures plot slides clean

all: evaluate figures

fetch:
	python3 scripts/fetch_data.py

reference: fetch
	python3 scripts/build_reference.py

simulate: reference
	python3 scripts/simulate.py

classify: simulate
	python3 scripts/classify.py

evaluate: classify
	python3 scripts/evaluate.py

figures: evaluate
	python3 scripts/plot_complementary.py
	python3 scripts/make_slides.py

plot: figures

slides: figures
	pandoc slides.md -t beamer -o slides.pdf --pdf-engine=xelatex

clean:
	rm -rf results/benchmark results/reference
