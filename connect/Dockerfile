FROM confluentinc/cp-kafka-connect:latest

RUN confluent-hub install --no-prompt debezium/debezium-connector-mysql:latest && \
    confluent-hub install --no-prompt confluentinc/kafka-connect-jdbc:latest

# Put MySQL JDBC driver inside the JDBC plugin folder (classloader isolation!)
RUN curl -fsSL -o /tmp/mysql-connector-j.jar \
      https://repo1.maven.org/maven2/com/mysql/mysql-connector-j/8.4.0/mysql-connector-j-8.4.0.jar && \
    mkdir -p /usr/share/confluent-hub-components/confluentinc-kafka-connect-jdbc/lib && \
    cp /tmp/mysql-connector-j.jar /usr/share/confluent-hub-components/confluentinc-kafka-connect-jdbc/lib/ && \
    rm -f /tmp/mysql-connector-j.jar
