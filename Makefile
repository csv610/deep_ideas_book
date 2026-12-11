LATEXMK ?= latexmk

.PHONY: pdf clean check

pdf:
	$(LATEXMK) -pdf -interaction=nonstopmode deep_think.tex

clean:
	$(LATEXMK) -C deep_think.tex

check:
	python3 scripts/check_sources.py
	@! rg -n -F -e 'verified determination of $S(6)' -e 'strict inclusions' -e 'github.com/...' --glob '!chapter_template.tex' chapters deep_think.tex README.md
