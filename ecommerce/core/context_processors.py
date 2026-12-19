def currency_context(request):
    selected_currency = request.session.get('currency', 'USD')
    if selected_currency not in {'USD', 'INR'}:
        selected_currency = 'INR'
    return {
        'current_currency': selected_currency
    }
