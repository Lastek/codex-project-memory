#include "catalog.hpp"
namespace catalog {
State apply(State before, Event event) {
    if (before == State::Archived || event == Event::Archive) return State::Archived;
    return State::Public;
}
}
