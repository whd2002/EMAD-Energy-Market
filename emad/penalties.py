def shortfall_penalty(declared, deliverable, retail_tariff, multiplier=2.0, tolerance=0.0):
    if min(declared, deliverable, retail_tariff, tolerance) < 0 or multiplier <= 1:
        raise ValueError('Penalty inputs must be nonnegative')
    return multiplier * retail_tariff * max(0.0, declared - deliverable - tolerance)


def externality_penalty(honest_other_utilities, actual_other_utilities,
                        honest_own_utility, actual_own_utility):
    if len(honest_other_utilities) != len(actual_other_utilities):
        raise ValueError('Counterfactual utility vectors must align')
    harm = sum(max(0.0, honest - actual) for honest, actual in zip(honest_other_utilities, actual_other_utilities))
    return max(harm, honest_own_utility - actual_own_utility)
