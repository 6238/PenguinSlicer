"""No change to the printer connector in Python is missed by the one in Rust.

`ported_from_python.toml` holds, for each file of the Python connector and each of its test files,
the state that was ported and the Rust files that answer to it, or why it is not ported. A file that
has changed since fails here, with the command that shows what changed. Carry the change to the Rust
connector with its test, or find that it needs none; then write the new hash. The commit says which.

It needs no git and no Rust."""

import hashlib
import tomllib
from pathlib import Path

DELIVERY = Path(__file__).resolve().parents[1]
LIST = DELIVERY / 'tests' / 'ported_from_python.toml'
PYTHON = DELIVERY / 'connector'
RUST = DELIVERY / 'connector-rust'


def hash_of(content):
    """The hash git names a file's content by."""
    return hashlib.sha1(b'blob %d\0' % len(content) + content).hexdigest()


def files_of(folder):
    """Every Python file of the connector and its tests, by its path in `folder`."""
    return {path.relative_to(folder).as_posix(): path.read_bytes()
            for path in folder.rglob('*.py')
            if not any(part.startswith('.') for part in path.relative_to(folder).parts)}


def faults(listed, files, rust):
    """What is wrong with the list, a line each. `rust` says whether a Rust file is there."""
    found = [f'{name} is not in the list: say which Rust files answer to it, or why none does. '
             f'Its hash is {hash_of(files[name])}' for name in sorted(set(files) - set(listed))]
    for name, entry in listed.items():
        if name not in files:
            found.append(f'{name} is in the list and gone from delivery/connector')
            continue
        now = hash_of(files[name])
        if entry['hash'] != now:
            found.append(f'{name} has changed since it was ported. See what changed, from the '
                         f"repository's root:\n"
                         f'    git diff {entry["hash"]} delivery/connector/{name}\n'
                         f'  Then write the new hash: {now}')
        if bool(entry.get('rust')) == bool(entry.get('not_ported')):
            found.append(f'{name} needs its Rust files, or the reason it is not ported')
        found += [f'{name} names {file}, which delivery/connector-rust does not hold'
                  for file in entry.get('rust', ()) if not rust(file)]
    return found


def test_the_rust_connector_answers_to_the_python_one_as_it_is():
    listed = tomllib.loads(LIST.read_text(encoding='utf-8'))
    wrong = faults(listed, files_of(PYTHON), lambda file: (RUST / file).is_file())
    assert not wrong, f'{LIST.name}:\n' + '\n'.join(wrong)


def test_each_fault_of_the_list_is_found():
    # The hash is git's own: `printf 'a = 1\n' | git hash-object --stdin`.
    ported = {'hash': '1337a530cbc1bd7d20aee2d80f1f174a9182417d', 'rust': ['src/a.rs']}
    files = {'a.py': b'a = 1\n'}

    def found(entry, files=files):
        return faults({'a.py': entry}, files, lambda file: file == 'src/a.rs')

    assert found(ported) == []
    (changed,) = found(ported, {'a.py': b'a = 2\n'})
    assert f'git diff {ported["hash"]} delivery/connector/a.py\n' in changed
    assert hash_of(b'a = 2\n') in changed
    (new,) = found(ported, {**files, 'b.py': b''})
    assert new.startswith('b.py is not in the list')
    (gone,) = found(ported, {})
    assert 'gone' in gone
    assert len(found({'hash': ported['hash']})) == 1
    assert len(found({**ported, 'not_ported': 'why'})) == 1
    assert len(found({**ported, 'rust': ['src/a.rs', 'src/b.rs']})) == 1
