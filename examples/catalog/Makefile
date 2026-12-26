.PHONY: check
check:
	c++ -std=c++17 -Wall -Wextra -fsyntax-only src/catalog.cpp
	python3 -I verification/memory.py check archive-final
