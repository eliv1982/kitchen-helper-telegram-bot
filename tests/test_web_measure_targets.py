"""KH-F01-B1: the pure adapter between the accepted B0 core and the Web presentation.

Nothing here touches a database, a provider or a page. The tests pin the three owner
corrections and the arithmetic the core was accepted with:

  * metric volumes are offered in the person's glass, and only when the 5% practical
    rounding gate passes (otherwise no hint, never an invented approximation);
  * a household conversion with no practical rounded value is still presented exactly
    (the page shows "Точно: ..."), including a fractional source capacity;
  * a source-glass clarification applies only to undeclared glass terms, so a recipe
    mixing `1 стакан` with `1 стакан 240 мл` never produces an artificial conflict and
    neither declaration nor the original parsed quantity is changed.
"""

from collections.abc import Sequence
from fractions import Fraction
from uuid import UUID

import pytest

from house_helper.core.ingredient_reference import (
    DEFAULT_REGISTRY,
    REGISTRY_REVISION,
    ReferenceRegistry,
)
from house_helper.core.measures import (
    ConversionReason,
    ConversionStatus,
    MeasureVolumes,
    Unit,
)
from house_helper.core.recipes import MAX_RECIPES_PER_REPLY, Ingredient
from house_helper.web import measure_targets
from house_helper.web.measure_targets import (
    PRESENTATION_EXACT,
    PRESENTATION_NONE,
    PRESENTATION_ROUNDED,
    SOURCE_HOUSEHOLD,
    SOURCE_METRIC_VOLUME,
    IngredientConversion,
    measure_block,
    measure_block_for_recipe,
    measure_block_v2,
    volumes,
)

DEFAULT = volumes()


def convert(text, target=DEFAULT, **kwargs):
    return measure_targets.convert_ingredient(0, text, target, **kwargs)


# --- target context --------------------------------------------------------------------


def test_missing_personal_values_resolve_to_the_system_defaults():
    resolved = volumes()

    assert (resolved.glass_ml, resolved.teaspoon_ml, resolved.tablespoon_ml) == (250, 5, 15)


def test_a_personal_value_is_used_for_the_target_and_nothing_else():
    target = volumes(glass_ml=240, teaspoon_ml=4, tablespoon_ml=20)

    assert (target.glass_ml, target.teaspoon_ml, target.tablespoon_ml) == (240, 4, 20)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"glass_ml": 49},
        {"glass_ml": 1001},
        {"teaspoon_ml": 0},
        {"teaspoon_ml": 21},
        {"tablespoon_ml": 4},
        {"tablespoon_ml": 51},
        {"glass_ml": 240.0},
        {"glass_ml": True},
    ],
)
def test_an_out_of_range_or_non_exact_target_is_refused_not_clamped(kwargs):
    with pytest.raises((TypeError, ValueError)):
        volumes(**kwargs)


# --- household amounts -------------------------------------------------------------------


def test_a_declared_nonstandard_source_glass_is_used_exactly():
    conversion = convert("1 стакан 200 мл")

    assert conversion.status == ConversionStatus.NOMINAL_HOUSEHOLD.value
    assert conversion.reason == ConversionReason.CONVERTED.value
    assert conversion.source_kind == SOURCE_HOUSEHOLD
    assert conversion.target_unit is Unit.GLASS
    assert conversion.exact_amount == Fraction(4, 5)
    assert conversion.rounded is None  # no practical value passes the 5% gate
    assert conversion.presentation == PRESENTATION_EXACT
    assert conversion.identical is False


def test_a_fractional_source_capacity_is_kept_exactly():
    conversion = convert("1 стакан 237,5 мл")

    assert conversion.exact_amount == Fraction(19, 20)
    assert conversion.rounded is None
    assert conversion.presentation == PRESENTATION_EXACT


def test_a_source_already_in_the_same_unit_and_size_is_not_repeated():
    conversion = convert("2 ст. л.")

    assert conversion.exact_amount == Fraction(2)
    assert conversion.identical is True
    assert conversion.presentation == PRESENTATION_NONE


def test_a_personal_tablespoon_rescales_a_declared_source_spoon():
    conversion = convert("2 ст. л.", volumes(tablespoon_ml=20))

    assert conversion.exact_amount == Fraction(3, 2)
    assert conversion.rounded.amount == Fraction(3, 2)
    assert conversion.rounded.relative_error == 0
    assert conversion.presentation == PRESENTATION_ROUNDED
    assert conversion.identical is False


def test_a_personal_teaspoon_rescales_a_declared_source_spoon():
    conversion = convert("1 ч. л.", volumes(teaspoon_ml=4))

    assert conversion.exact_amount == Fraction(5, 4)
    assert conversion.presentation == PRESENTATION_ROUNDED
    assert conversion.rounded.amount == Fraction(5, 4)


def test_two_teaspoons_at_five_millilitres_in_a_six_millilitre_spoon():
    """The pinned arithmetic: exact 5/3, and 7/4 only because it passes the 5% gate."""
    conversion = convert("2 ч. л.", volumes(teaspoon_ml=6))

    assert conversion.exact_amount == Fraction(5, 3)
    assert conversion.exact_amount != Fraction(3, 2)  # not 1½
    assert conversion.rounded.amount == Fraction(7, 4)
    assert conversion.rounded.relative_error == Fraction(1, 20)
    assert conversion.rounded.relative_error <= Fraction(1, 20)  # the gate is inclusive
    assert conversion.presentation == PRESENTATION_ROUNDED


def test_a_mixed_household_quantity_uses_the_largest_present_unit():
    conversion = convert("1 ст. л. + 1 ч. л.")

    assert conversion.target_unit is Unit.TABLESPOON
    assert conversion.exact_amount == Fraction(4, 3)
    assert conversion.presentation == PRESENTATION_EXACT  # no quarter passes 5%


def test_a_glass_anywhere_makes_the_glass_the_target_of_a_mixture():
    conversion = convert("1 стакан 200 мл + 2 ст. л.")

    assert conversion.target_unit is Unit.GLASS
    assert conversion.exact_amount == Fraction(230, 250)  # 200 + 30 mL over the 250 mL glass


# --- metric volumes (owner correction 1) ---------------------------------------------------


@pytest.mark.parametrize(
    ("text", "personal", "exact", "rounded"),
    [
        ("500 мл", None, Fraction(2), Fraction(2)),
        ("750 мл", None, Fraction(3), Fraction(3)),
        ("1 л", None, Fraction(4), Fraction(4)),
        ("480 мл", 240, Fraction(2), Fraction(2)),
        ("1 л 200 мл", None, Fraction(24, 5), Fraction(5)),
    ],
)
def test_a_metric_volume_becomes_the_persons_glass_when_it_is_practically_usable(
    text, personal, exact, rounded
):
    target = DEFAULT if personal is None else volumes(glass_ml=personal)

    conversion = convert(text, target)

    assert conversion.source_kind == SOURCE_METRIC_VOLUME
    assert conversion.target_unit is Unit.GLASS
    assert conversion.exact_amount == exact
    assert conversion.rounded.amount == rounded
    assert conversion.presentation == PRESENTATION_ROUNDED
    assert conversion.identical is False


def test_a_metric_volume_with_no_practical_glass_value_is_not_approximated():
    conversion = convert("100 мл")

    assert conversion.exact_amount == Fraction(2, 5)
    assert conversion.rounded is None
    assert conversion.presentation == PRESENTATION_NONE  # the original metric amount stays


def test_metric_volumes_are_never_turned_into_spoons():
    conversion = convert("375 мл")

    assert conversion.target_unit is Unit.GLASS


# --- what B1 does not convert ---------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "300 г",
        "1 кг",
        "1 кг 200 г",
        "2 ст. л. с горкой",
        "1 стакан с горкой",
        "по вкусу",
        "немного",
        "2–3 ст. л.",
        "2 шт.",
        "пачка",
        "1 чашка",
        "1 стакан 30 мл",  # outside the approved source fence: unsupported, not guessed
    ],
)
def test_mass_unsupported_ambiguous_and_qualitative_amounts_are_not_presented(text):
    assert convert(text) is None


# --- source-glass clarification (owner correction 3) ---------------------------------------


def test_an_undeclared_source_glass_asks_for_a_clarification_and_is_never_defaulted():
    conversion = convert("1 стакан")

    assert conversion.status == ConversionStatus.CLARIFICATION_REQUIRED.value
    assert conversion.reason == ConversionReason.GLASS_SIZE_REQUIRED.value
    assert conversion.exact_amount is None
    assert conversion.presentation == PRESENTATION_NONE
    block = measure_block(["1 стакан"], DEFAULT)
    assert block["source_glass_required"] is True
    assert block["source_glass_ml"] is None


def test_a_clarification_resolves_the_undeclared_glass():
    conversion = convert("1 стакан", source_glass_ml=200)

    assert conversion.status == ConversionStatus.NOMINAL_HOUSEHOLD.value
    assert conversion.exact_amount == Fraction(4, 5)
    assert conversion.presentation == PRESENTATION_EXACT


def test_a_declared_capacity_is_not_overridden_by_a_clarification():
    conversion = convert("1 стакан 240 мл", source_glass_ml=200)

    assert conversion.status == ConversionStatus.NOMINAL_HOUSEHOLD.value
    assert conversion.reason == ConversionReason.CONVERTED.value  # no artificial conflict
    assert conversion.exact_amount == Fraction(24, 25)


def test_declared_and_undeclared_terms_in_one_recipe_keep_their_own_capacities():
    amounts = ["1 стакан", "1 стакан 240 мл"]

    block = measure_block(amounts, DEFAULT, source_glass_ml=200)

    first, second = block["ingredients"]
    assert first["status"] == ConversionStatus.NOMINAL_HOUSEHOLD.value
    assert first["exact"] == {"numerator": 4, "denominator": 5}  # A uses the chosen 200
    assert second["status"] == ConversionStatus.NOMINAL_HOUSEHOLD.value
    assert second["exact"] == {"numerator": 24, "denominator": 25}  # B keeps its own 240
    assert all(item["reason"] == ConversionReason.CONVERTED.value for item in block["ingredients"])
    assert block["source_glass_required"] is True  # A still contains an undeclared glass


def test_a_compound_amount_applies_the_clarification_only_to_its_undeclared_term():
    text = "1 стакан + 1 стакан 240 мл"

    conversion = convert(text, source_glass_ml=200)

    # 200 + 240 = 440 mL; the personal 250 mL glass holds 44/25 of it.
    assert conversion.exact_amount == Fraction(44, 25)
    # The parsed source is untouched: the undeclared term is still undeclared and the
    # declared one still says 240.
    assert [part.glass_ml for part in conversion.source_quantity.parts] == [None, 240]
    assert conversion.source_quantity.text == text


def test_the_original_recipe_text_and_quantity_are_never_changed():
    text = "1 стакан + 1 стакан 240 мл"

    conversion = convert(text, source_glass_ml=200)

    assert conversion.source == text
    assert conversion.source_quantity.text == text
    assert conversion.source_quantity.parts[1].glass_ml == 240


def test_a_clarification_outside_the_approved_fence_is_refused():
    for value in (49, 1001, 0, -1, 240.0, True):
        with pytest.raises((TypeError, ValueError)):
            convert("1 стакан", source_glass_ml=value)


def test_a_personal_target_glass_never_resolves_a_source_glass():
    # The target is the person's own 400 mL glass; the source still needs a clarification.
    conversion = convert("1 стакан", volumes(glass_ml=400))

    assert conversion.status == ConversionStatus.CLARIFICATION_REQUIRED.value
    assert conversion.exact_amount is None


def test_a_clarification_equal_to_the_target_glass_makes_the_conversion_identical():
    conversion = convert("1 стакан", volumes(glass_ml=250), source_glass_ml=250)

    assert conversion.exact_amount == Fraction(1)
    assert conversion.identical is True
    assert conversion.presentation == PRESENTATION_NONE


# --- the machine-readable block ---------------------------------------------------------------


def test_the_block_carries_exact_integers_and_never_a_float():
    block = measure_block(
        ["1 стакан 237,5 мл", "2 ч. л.", "300 г"],
        volumes(teaspoon_ml=6),
        source_glass_ml=None,
    )

    assert block["target"] == {"glass_ml": 250, "teaspoon_ml": 6, "tablespoon_ml": 15}
    assert block["source_glass_ml"] is None
    assert block["source_glass_required"] is False
    assert [item["position"] for item in block["ingredients"]] == [0, 1]  # mass is absent
    for item in block["ingredients"]:
        assert item["source_kind"] in {SOURCE_HOUSEHOLD, SOURCE_METRIC_VOLUME}
        assert item["presentation"] in {
            PRESENTATION_ROUNDED,
            PRESENTATION_EXACT,
            PRESENTATION_NONE,
        }
        for value in (item["exact"], item["rounded"]):
            if value is not None:
                assert isinstance(value["numerator"], int)
                assert isinstance(value["denominator"], int)
        if item["rounded"] is not None:
            error = item["rounded"]["relative_error"]
            assert isinstance(error["numerator"], int) and isinstance(error["denominator"], int)
    # 237.5 mL in a 250 mL glass is exact 19/20, with no rounded value.
    assert block["ingredients"][0]["exact"] == {"numerator": 19, "denominator": 20}
    assert block["ingredients"][0]["rounded"] is None
    # 2 tsp at 6 mL is exact 5/3 with a practical 7/4 (1/20 error).
    assert block["ingredients"][1]["exact"] == {"numerator": 5, "denominator": 3}
    assert block["ingredients"][1]["rounded"] == {
        "numerator": 7,
        "denominator": 4,
        "relative_error": {"numerator": 1, "denominator": 20},
    }


def test_the_block_marks_which_amounts_still_need_a_source_glass():
    block = measure_block(["1 стакан", "1 стакан 240 мл", "500 мл"], DEFAULT)

    assert block["source_glass_required"] is True
    assert [item["status"] for item in block["ingredients"]] == [
        ConversionStatus.CLARIFICATION_REQUIRED.value,
        ConversionStatus.NOMINAL_HOUSEHOLD.value,
        ConversionStatus.NOMINAL_HOUSEHOLD.value,
    ]


def test_the_adapter_returns_the_accepted_core_statuses_and_reasons_unchanged():
    conversion = convert("1 стакан")

    assert isinstance(conversion, IngredientConversion)
    assert conversion.status == ConversionStatus.CLARIFICATION_REQUIRED.value
    assert conversion.reason == ConversionReason.GLASS_SIZE_REQUIRED.value


def test_a_measure_volumes_target_is_required():
    with pytest.raises(TypeError):
        measure_targets.convert_ingredient(0, "500 мл", object())  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        measure_block(["500 мл"], object())  # type: ignore[arg-type]


def test_the_adapter_resolves_nothing_itself():
    # The target is used exactly as resolved by resolve_target_measures; the adapter never
    # consults the system defaults on its own (that is shown by the two cases above) and
    # never writes anything.
    conversion = convert("1 стакан 200 мл", MeasureVolumes(glass_ml=250))

    assert conversion.exact_amount == Fraction(4, 5)


# --- PP-01-A2-2: one shared composer, two legitimate bindings ---------------------------------

CONVERSATION = UUID("00000000-0000-4000-8000-0000000000aa")

SAMPLE_INGREDIENTS = (
    Ingredient("вода", "1 стакан"),
    Ingredient("молоко", "1 стакан 240 мл"),
    Ingredient("масло", "2 ст. л."),
    Ingredient("соль", "300 г"),
)
SAMPLE_STEPS = ("Добавьте 1 стакан воды.", "Влейте 500 мл молока.")

# A registry revision that is observably not the shipped default: an empty catalogue at
# its own revision. It exists only to prove that both wrappers pass the registry they
# were given through to the composition instead of silently using DEFAULT_REGISTRY.
SYNTHETIC_REGISTRY = ReferenceRegistry(
    revision="test-synthetic-2026-12-02",
    sources=(),
    evidence=(),
    ingredients=(),
    generic_words=(),
    pieces=(),
    volume_references=(),
    piece_references=(),
)


def favorites_block(target=DEFAULT, **kwargs):
    return measure_block_v2(SAMPLE_INGREDIENTS, SAMPLE_STEPS, target, **kwargs)


def recipe_block(target=DEFAULT, **kwargs):
    return measure_block_for_recipe(
        SAMPLE_INGREDIENTS,
        SAMPLE_STEPS,
        target,
        conversation_id=CONVERSATION,
        message_id=7,
        position=2,
        **kwargs,
    )


def unbind(block):
    """The composition without its surface binding: the shared semantic payload."""
    return {
        key: value
        for key, value in block.items()
        if key not in {"favorite_version", "recipe_identity"}
    }


def test_the_reader_block_is_the_favorites_composition_with_its_own_binding():
    favorites = favorites_block(favorite_version=9)
    reader = recipe_block()

    assert favorites["schema_version"] == reader["schema_version"] == 2
    assert favorites["favorite_version"] == 9
    assert "favorite_version" not in reader  # never fabricated, never removed afterwards
    assert reader["recipe_identity"] == {
        "conversation_id": str(CONVERSATION),
        "message_id": 7,
        "position": 2,
    }
    assert "recipe_identity" not in favorites
    assert unbind(reader) == unbind(favorites)


@pytest.mark.parametrize("registry", [DEFAULT_REGISTRY, SYNTHETIC_REGISTRY])
@pytest.mark.parametrize(
    ("target", "source_glass_ml"),
    [
        (DEFAULT, None),
        (volumes(glass_ml=240), 200),
        (volumes(glass_ml=200, teaspoon_ml=4, tablespoon_ml=20), 250),
    ],
)
def test_parity_holds_for_personal_targets_registry_and_clarifications(
    target, source_glass_ml, registry
):
    favorites = favorites_block(
        target,
        favorite_version=1,
        source_glass_ml=source_glass_ml,
        reference_registry=registry,
    )
    reader = recipe_block(
        target,
        source_glass_ml=source_glass_ml,
        reference_registry=registry,
    )

    assert unbind(reader) == unbind(favorites)
    assert reader["source_glass_ml"] == source_glass_ml == favorites["source_glass_ml"]
    # Both wrappers actually used the registry they were handed: a wrapper that dropped
    # it would report the shipped revision instead of the synthetic one (V07B-R1-F03).
    assert reader["mass_conversions"]["registry_revision"] == registry.revision
    assert favorites["mass_conversions"]["registry_revision"] == registry.revision
    # The released per-item semantics travel unchanged.
    assert reader["steps_source_glass_required"] == favorites["steps_source_glass_required"]
    assert reader["analysis"] == favorites["analysis"]


def test_the_supplied_registry_is_observably_not_the_default():
    """V07B-R1-F03: the same inputs under a distinguishable registry prove forwarding.

    The parity test above passes a registry explicitly; this one shows the synthetic
    registry's outcome really differs from the default, and that omitting the argument
    selects the production default rather than a wrapper-local fallback.
    """
    reader = recipe_block(reference_registry=SYNTHETIC_REGISTRY)
    favorites = favorites_block(
        favorite_version=1, reference_registry=SYNTHETIC_REGISTRY
    )
    default_reader = recipe_block(reference_registry=DEFAULT_REGISTRY)
    omitted_reader = recipe_block()

    assert reader["mass_conversions"]["registry_revision"] == SYNTHETIC_REGISTRY.revision
    assert favorites["mass_conversions"]["registry_revision"] == SYNTHETIC_REGISTRY.revision
    assert default_reader["mass_conversions"]["registry_revision"] == REGISTRY_REVISION
    assert omitted_reader["mass_conversions"]["registry_revision"] == REGISTRY_REVISION
    assert reader["mass_conversions"] != default_reader["mass_conversions"]
    assert unbind(reader) == unbind(favorites)


def test_the_reader_accepts_missing_lists_like_the_favorites_surface():
    favorites = measure_block_v2(None, None, DEFAULT, favorite_version=1)
    reader = measure_block_for_recipe(
        None,
        None,
        DEFAULT,
        conversation_id=CONVERSATION,
        message_id=1,
        position=0,
    )

    assert unbind(reader) == unbind(favorites)
    assert reader["ingredients"] == [] and reader["steps"] == []


def test_both_wrappers_call_the_one_shared_composer(monkeypatch):
    calls = []
    real = measure_targets._compose_annotations

    def counting(*args, **kwargs):
        calls.append(args[0])
        return real(*args, **kwargs)

    monkeypatch.setattr(measure_targets, "_compose_annotations", counting)

    favorites = favorites_block(favorite_version=1)
    reader = recipe_block()

    # One composition per surface: there is no second algorithm to drift from the first.
    assert len(calls) == 2
    assert unbind(reader) == unbind(favorites)


@pytest.mark.parametrize(
    "binding",
    [
        {"conversation_id": str(CONVERSATION)},  # raw request text is not an identity
        {"conversation_id": None},
        {"message_id": 0},
        {"message_id": -1},
        {"message_id": True},
        {"message_id": "7"},
        {"message_id": 1.0},
        {"position": -1},
        {"position": True},
        {"position": "0"},
        # The position domain is the protocol's five recipes (V07B-R1-F01 keeps the
        # recipe-read domain, not A2-1's safe-integer message cap, for the message id).
        {"position": MAX_RECIPES_PER_REPLY},
        {"position": MAX_RECIPES_PER_REPLY + 1},
        {"position": 10},
    ],
)
def test_an_invalid_recipe_binding_is_refused_not_repaired(binding):
    kwargs = {"conversation_id": CONVERSATION, "message_id": 7, "position": 0, **binding}

    with pytest.raises(TypeError):
        measure_block_for_recipe(SAMPLE_INGREDIENTS, SAMPLE_STEPS, DEFAULT, **kwargs)


def test_both_surfaces_refuse_the_same_malformed_inputs():
    with pytest.raises(TypeError):
        measure_block_v2("вода", SAMPLE_STEPS, DEFAULT, favorite_version=1)
    with pytest.raises(TypeError):
        measure_block_for_recipe(
            "вода",
            SAMPLE_STEPS,
            DEFAULT,
            conversation_id=CONVERSATION,
            message_id=1,
            position=0,
        )
    with pytest.raises(TypeError):
        measure_block_for_recipe(
            SAMPLE_INGREDIENTS,
            SAMPLE_STEPS,
            object(),
            conversation_id=CONVERSATION,
            message_id=1,
            position=0,
        )
    for value in (49, 1001, 0, 240.0, True):
        with pytest.raises((TypeError, ValueError)):
            measure_block_for_recipe(
                SAMPLE_INGREDIENTS,
                SAMPLE_STEPS,
                DEFAULT,
                conversation_id=CONVERSATION,
                message_id=1,
                position=0,
                source_glass_ml=value,
            )


# --- Teya IM-F06: the released Favorites validation order ------------------------------------


class _TrackedSequence(Sequence):
    """A Sequence that records each time it is materialized.

    It subclasses `collections.abc.Sequence`, so the production type check accepts it;
    its `__iter__` is what materialization would call, and it counts those calls.
    Iteration can run code or raise, so where it happens relative to the registry check
    is observable.
    """

    def __init__(self, items) -> None:
        self._items = tuple(items)
        self.iterations = 0

    def __len__(self) -> int:
        return len(self._items)

    def __getitem__(self, index):
        return self._items[index]

    def __iter__(self):
        self.iterations += 1
        return iter(self._items)


class _ExplodingSequence(_TrackedSequence):
    """A Sequence whose materialization raises: it must happen only after a valid registry."""

    def __iter__(self):
        self.iterations += 1
        raise RuntimeError("this sequence must not be materialized")


def favorites_call(ingredients, steps, registry):
    return measure_block_v2(
        ingredients,
        steps,
        DEFAULT,
        favorite_version=1,
        reference_registry=registry,
    )


def reader_call(ingredients, steps, registry):
    return measure_block_for_recipe(
        ingredients,
        steps,
        DEFAULT,
        conversation_id=CONVERSATION,
        message_id=7,
        position=0,
        reference_registry=registry,
    )


@pytest.mark.parametrize("build", [favorites_call, reader_call])
def test_an_invalid_registry_is_refused_before_the_sequences_are_materialized(build):
    ingredients = _TrackedSequence(SAMPLE_INGREDIENTS)
    steps = _TrackedSequence(SAMPLE_STEPS)

    with pytest.raises(TypeError, match="reference_registry"):
        build(ingredients, steps, object())

    assert (ingredients.iterations, steps.iterations) == (0, 0)


@pytest.mark.parametrize("build", [favorites_call, reader_call])
def test_a_sequence_type_error_still_precedes_the_registry_validation(build):
    # The type rule is not weakened by the correction: a bare string is refused as a
    # sequence before the (also invalid) registry is looked at.
    with pytest.raises(TypeError, match="ingredients must be a sequence"):
        build("вода", SAMPLE_STEPS, object())


@pytest.mark.parametrize("build", [favorites_call, reader_call])
def test_a_sequence_is_materialized_once_after_a_valid_registry(build):
    ingredients = _TrackedSequence(SAMPLE_INGREDIENTS)
    steps = _TrackedSequence(SAMPLE_STEPS)

    block = build(ingredients, steps, DEFAULT_REGISTRY)

    assert block["schema_version"] == 2
    assert (ingredients.iterations, steps.iterations) == (1, 1)


@pytest.mark.parametrize("build", [favorites_call, reader_call])
def test_registry_validation_precedes_a_sequence_whose_iteration_raises(build):
    ingredients = _ExplodingSequence(SAMPLE_INGREDIENTS)

    with pytest.raises(TypeError, match="reference_registry"):
        build(ingredients, SAMPLE_STEPS, object())
    assert ingredients.iterations == 0

    with pytest.raises(RuntimeError, match="must not be materialized"):
        build(ingredients, SAMPLE_STEPS, DEFAULT_REGISTRY)
    assert ingredients.iterations == 1


# --- V07B-R1-F01: the Reader binding's identity domain ---------------------------------------

# The effective maximum of the existing recipe-read path: one to eighteen ASCII digits
# with a numeric ceiling of 2**62, so this eighteen-digit value is the largest identity
# the endpoint can name. The pure composer must not impose a narrower bound.
MAX_EFFECTIVE_READ_DOMAIN_IDENTITY = 999_999_999_999_999_999


@pytest.mark.parametrize(
    "message_id",
    [1, 2**53 - 1, 2**53, 2**53 + 1, MAX_EFFECTIVE_READ_DOMAIN_IDENTITY],
)
def test_the_reader_binding_preserves_each_valid_identity_exactly(message_id):
    """The identity the authoritative read resolved is carried through unchanged.

    This includes 2**53 - 1, 2**53 and 2**53 + 1: the A2-1 transport and durable-binding
    cap (2**53 - 1) governs bound chat, not ordinary recipe reading, so a valid stored
    identity above it must still compose rather than become a composition failure.
    """
    block = measure_block_for_recipe(
        SAMPLE_INGREDIENTS,
        SAMPLE_STEPS,
        DEFAULT,
        conversation_id=CONVERSATION,
        message_id=message_id,
        position=0,
    )

    assert block["recipe_identity"] == {
        "conversation_id": str(CONVERSATION),
        "message_id": message_id,
        "position": 0,
    }


@pytest.mark.parametrize("position", [0, MAX_RECIPES_PER_REPLY - 1])
def test_the_reader_binding_accepts_each_recipe_position(position):
    block = measure_block_for_recipe(
        SAMPLE_INGREDIENTS,
        SAMPLE_STEPS,
        DEFAULT,
        conversation_id=CONVERSATION,
        message_id=7,
        position=position,
    )

    assert block["recipe_identity"]["position"] == position
