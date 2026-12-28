from metatrader.application.ports.terminal_observation import TerminalObservationPort


def _public_protocol_methods(protocol: type[object]) -> set[str]:
    return {
        name
        for name, value in vars(protocol).items()
        if callable(value) and not name.startswith("_")
    }


def test_terminal_observation_port_exposes_only_read_operations() -> None:
    assert _public_protocol_methods(TerminalObservationPort) == {
        "capture_snapshot",
        "inspect_instrument",
    }
