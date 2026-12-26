#include "catalog.hpp"
#include <iostream>

using catalog::Event;
using catalog::State;

const char* name(State state) {
    switch (state) {
        case State::Draft: return "Draft";
        case State::Public: return "Public";
        case State::Archived: return "Archived";
    }
    return "unknown";
}

const char* name(Event event) {
    switch (event) {
        case Event::Publish: return "Publish";
        case Event::Archive: return "Archive";
    }
    return "unknown";
}

int main() {
    for (auto state : {State::Draft, State::Public, State::Archived}) {
        for (auto event : {Event::Publish, Event::Archive}) {
            std::cout << name(state) << ' ' << name(event) << ' '
                      << name(catalog::apply(state, event)) << '\n';
        }
    }
}
