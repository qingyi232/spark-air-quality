FROM eclipse-temurin:8-jdk

ENV FLUME_VERSION=1.11.0
ENV FLUME_HOME=/opt/flume

RUN apt-get update && apt-get install -y wget curl && \
    wget https://dlcdn.apache.org/flume/${FLUME_VERSION}/apache-flume-${FLUME_VERSION}-bin.tar.gz || \
    wget https://archive.apache.org/dist/flume/${FLUME_VERSION}/apache-flume-${FLUME_VERSION}-bin.tar.gz && \
    tar -xzf apache-flume-${FLUME_VERSION}-bin.tar.gz && \
    mv apache-flume-${FLUME_VERSION}-bin ${FLUME_HOME} && \
    rm apache-flume-${FLUME_VERSION}-bin.tar.gz && \
    apt-get clean

COPY conf/flume.conf ${FLUME_HOME}/conf/flume.conf

WORKDIR ${FLUME_HOME}

CMD ["bin/flume-ng", "agent", "-n", "agent", "-c", "conf", "-f", "conf/flume.conf", "-Dflume.root.logger=INFO,console"]
