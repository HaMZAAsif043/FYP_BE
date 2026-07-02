import requests

def fetch_currency_data(currency,price):
    currency = currency.lower()
    url = f"https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/{currency}.json"
    response = requests.get(url)
    if response.status_code == 200:
        data =  response.json()
        currency = data.get(f'{currency}',{}).get('usd',None)
        price = float(price) * float(currency)
        total_price = {
            'price':price,
            'currency':'USD'
        }
        return total_price
    else:
        print(f"Error: Unable to fetch data (status code: {response.status_code})")
        return None

def format_hotel_data(hotel_offers_data,city_code,checkoutDate):
    
    formatted_data = []
    for hotel_offer in hotel_offers_data['data']:
        hotel_name = hotel_offer.get('name',None) or hotel_offer.get('hotel',{}).get('name',None)
        latitude = hotel_offer.get('hotel',{}).get('latitude',None) or hotel_offer.get('geocode',{}).get('latitude',None)
        longitude = hotel_offer.get('hotel',{}).get('longitude',None) or hotel_offer.get('geocode',{}).get('longitude',None)
        hotel_offer_details = hotel_offer['offers'][0]
        board_type = hotel_offer_details.get('boardType',None)
        room_category = hotel_offer_details.get('room',{}).get('typeEstimated',{}).get('category',None)
        no_of_beds = hotel_offer_details.get('room',{}).get('typeEstimated',{}).get('beds',None)
        bed_type = hotel_offer_details.get('room',{}).get('typeEstimated',{})
        bed_type = bed_type.get('bedtype',bed_type.get('bedType'))
        description = hotel_offer_details.get('room', {}).get('description', {}).get('text', None)
        start_date = hotel_offer_details.get('checkInDate',hotel_offer_details.get('price', {}).get('variations', {}).get('changes', [{}])[0].get('startDate', None))
        end_date = checkoutDate
        total_price = hotel_offer_details.get('price',{}).get('variations',{}).get('changes',[{}])[0].get('total',hotel_offer_details.get('price',{}).get('total',None))
        currency = hotel_offer_details.get('price',{}).get('currency',None)
        accepted_payment_methods = hotel_offer_details.get('policies',{}).get('guarantee',{}).get('acceptedPayments',{}).get('methods', None) 
        accepted_credit_cards = hotel_offer_details.get('policies',{}).get('guarantee',{}).get('acceptedPayments',{}).get('creditCards', None) 
        adults = hotel_offer_details.get('guests',{}).get('adults',None)
        data = fetch_currency_data(currency,total_price)
        if data:
            total_price = data.get('price',None)
            currency = data.get('currency',None)

        data = {'data':{
            'hotel_city':city_code,
            'hotel_name':hotel_name,
            'latitude':latitude,
            'longitude':longitude,
            'start_date':start_date,
            'end_date':end_date,
            'price':total_price,
            'currency':currency,
            'payment_methods':accepted_payment_methods,
            'credit_cards':accepted_credit_cards,
            'board_type':board_type,
            'room_category':room_category,
            'no_of_beds':no_of_beds,
            'bed_type':bed_type,
            'description':description,
            'adults':adults
        }}
        formatted_data.append(data)
    return formatted_data