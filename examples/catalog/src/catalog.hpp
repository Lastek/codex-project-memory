#pragma once
namespace catalog {
enum class State { Draft, Public, Archived };
enum class Event { Publish, Archive };
State apply(State before, Event event);
}
