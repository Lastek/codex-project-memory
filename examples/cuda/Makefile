RULE := verification/bend/grid-stride
ADAPTER := python3 -I -B $(RULE)/check.py

.PHONY: check model memcheck
check: model
	$(ADAPTER)
	$(ADAPTER) --regression

model:
	cd $(RULE) && bend PROOF.bend --verdict

memcheck: model
	$(ADAPTER) --memcheck
