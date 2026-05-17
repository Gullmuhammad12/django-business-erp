from django import template

register = template.Library()

def num_to_words(num):
    """Convert number to words - simple version"""
    ones = ['', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine']
    tens = ['', '', 'Twenty', 'Thirty', 'Forty', 'Fifty', 'Sixty', 'Seventy', 'Eighty', 'Ninety']
    teens = ['Ten', 'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen', 'Sixteen', 'Seventeen', 'Eighteen', 'Nineteen']
    
    def convert(n):
        if n < 10:
            return ones[n]
        elif n < 20:
            return teens[n - 10]
        elif n < 100:
            return tens[n // 10] + (' ' + ones[n % 10] if n % 10 else '')
        elif n < 1000:
            return ones[n // 100] + ' Hundred' + (' ' + convert(n % 100) if n % 100 else '')
        else:
            return ''
    
    num = int(num)
    if num == 0:
        return 'Zero'
    
    result = ''
    if num >= 100000:
        result += convert(num // 100000) + ' Lakh '
        num %= 100000
    if num >= 1000:
        result += convert(num // 1000) + ' Thousand '
        num %= 1000
    result += convert(num)
    
    return result.strip()

@register.filter(name='words')
def amount_in_words(value):
    return num_to_words(value)