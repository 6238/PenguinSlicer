"""The fixture's printer delivery codes and sentences."""

CODES = {
    'delivery.printer_busy': Code(
        'The printer is busy printing[ {name}| a file][, {percent} percent done].',
        'Wait for that print to finish, then send this one.', True, 'send'),
    'delivery.already_paired': Code(
        'A printer is already paired with this Onshape group.',
        'Unpair it first.', False, 'send'),
    'delivery.request_too_large': Code(
        'Something went wrong inside PenguinSlicer.',
        'Tell PenguinSlicer developers what you were doing when it happened.', False),
}
