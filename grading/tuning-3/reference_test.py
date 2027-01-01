from tax import sales_tax


def test_half_a_cent_of_tax_rounds_up():
    assert sales_tax(50, 5) == 3
