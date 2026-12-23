import pika
import json
import logging

logger = logging.getLogger("EventBus")

class EventBus:
    def __init__(self, host='localhost', queue_name='proctor_events'):
        self.host = host
        self.queue_name = queue_name
        self.connection = None
        self.channel = None
        self._connect()

    def _connect(self):
        try:
            self.connection = pika.BlockingConnection(pika.ConnectionParameters(host=self.host))
            self.channel = self.connection.channel()
            self.channel.queue_declare(queue=self.queue_name, durable=True)
            logger.info(f"Connected to Message Queue at {self.host}")
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {str(e)}")

    def publish(self, event_type, payload):
        """Publish an event to the queue."""
        if not self.channel: self._connect()
        
        message = {
            "event_type": event_type,
            "payload": payload,
            "timestamp": pika.spec.BasicProperties().timestamp
        }
        
        try:
            self.channel.basic_publish(
                exchange='',
                routing_key=self.queue_name,
                body=json.dumps(message),
                properties=pika.BasicProperties(
                    delivery_mode=2,  # make message persistent
                )
            )
        except Exception as e:
            logger.error(f"Failed to publish event: {str(e)}")

    def consume(self, callback):
        """Start consuming events with a callback function."""
        if not self.channel: self._connect()
        
        def internal_callback(ch, method, properties, body):
            data = json.loads(body)
            # Process event
            callback(data['event_type'], data['payload'])
            # Acknowledge
            ch.basic_ack(delivery_tag=method.delivery_tag)

        self.channel.basic_qos(prefetch_count=1) # Fair dispatch
        self.channel.basic_consume(queue=self.queue_name, on_message_callback=internal_callback)
        logger.info("Started consuming events...")
        self.channel.start_consuming()

    def close(self):
        if self.connection:
            self.connection.close()
