CXX = g++
CXXFLAGS = -Wall -Wextra -std=c++17

all: mytrace tests/crash

mytrace: src/main.cpp src/syscall_names.h
	$(CXX) $(CXXFLAGS) -o mytrace src/main.cpp

tests/crash: tests/crash.cpp
	$(CXX) -o tests/crash tests/crash.cpp

clean:
	rm -f mytrace tests/crash

.PHONY: all clean
