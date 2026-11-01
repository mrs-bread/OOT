import json

def handler(event, context):
    event = event or {}
    params = event.get('queryStringParameters') or {}
    
    name = params.get('name', 'Виноградник')
    return {
        'statusCode': 200,
        'headers': {'Content-Type': 'application/json'},
        'body': json.dumps({
            'message': f'Привет, {name}!',
            'project': 'Vineyard Cloud Analytics',
            'status': 'running'
        }, ensure_ascii=False)
    }