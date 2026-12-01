# Reboot Ballett

## Begriffe

- **Node**: VMs oder Hardware-Server, welche ggf. neugestartet werden müssen.
- **Reboot-Group**: Nodes in einer Reboot-Group dürfen unter keinen Umständen
  parallel neugestartet werden.
- **Prerequirement**: Eine Vorraussetzung, die Erfüllt sein muss, um einen
  Neustart durchzuführen. Es gibt globale Prerequirements, die für die
  komplette Infrastruktur gelten und lokale Prerequiremets, die für einen
  bestimmten Node gelten.
- **API/Reboot-Server**: Zentrale Web-API, die mit externen Systemen
  interagiert (Monitoring, Loadbalancer, ...) und globale Prerequirements prüft
  oder den Reboot des Nodes in der Infrastruktur vorbereitet.
- **Monitoring**: Ein zentrales Monitoring, um den Zustand der Infrastruktur
  oder einzelner (verteilter) Systeme durch den Reboot-Server abzufragen.
- **Loadbalancer**: Ein Loadbalancer, desser Backends durch den Reboot-Server
  abgefragt und vom Loadbalancer abgemeldet werden können.

## Konzept

Auf den Nodes wird (durch einen Cron-Job oder einen Systemd-Timer) regelmäßig
ein Script gestartet, um auf einen notwendigen Reboot zu prüfen. Um die Prüfung
durchzuführen, werden nacheinander verschiedene Prerequirements geprüft. Sobald
ein Prerequirement NICHT erfüllt ist, wird kein Reboot durchgeführt und die
weitere Prüfung abgebrochen. Sind alle Prerequirements erfüllt, wird sofort ein
Reboot durchgeführt.

Das Script wird alles 15 Minuten ausgefürt. Die aufrufenden Systeme (Cron-Job
oder Systemd-Timer) nutzen ein Spreading im selben Zeitfenster, um Reboots
gleichmäßiger zu verteilen und Lastspitzen zu vermeiden.

### Lokale Prerequirements

Das Script prüft folgende Prerequirements in dieser Reihenfolge:

#### Reboot required

Die VM benötigt einen Reboot.

#### Alle globalen Prerequirements sind erfüllt

Die VM fragt per JSON bei einer zentralen API ab, ob alle globalen
Prerequirements erfüllt sind. Es wird nur das Gesamtergebnis zurückgegeben und
ausgewertet (globale Prerequirements erfüllt / nicht erfüllt).

### Globale Prerequirements

Die zentrale API prüft im Kontext des anfragenden Nodes folgende
Prerequirements in dieser Reihenfolge:

#### Monitoring is green

Im Monitoring schlagen derzeit keine Checks an, die einen Reboot verhindern
(alle Datenbanken sind verfügbar, alle Datenquellen sind vollständig redundant,
es gibt keine erhöhten Fehlerraten, ...). Wenn das Prerequirement NICHT erfüllt
ist, werden keinerlei weitere Reboots ausgeführt, um den Zustand nicht weiter
zu verschlechtern.

#### Lock reboot group

Ist der Node Teil einer Reboot-Group, wird versucht in Valkey/Redis einen
globalen Lock für die Reboot-Group zu akquirieren. Kann der Lock akquiriert
werden, ist das Prerequirement erfüllt. Falls nicht, führt ein anderer Node der
Reboot-Group einen Reboot durch und das Prerequirement ist NICHT erfüllt, der
Reboot wird nicht duchgeführt.

##### Überlegungen

* Wird ein dauerhafter Lock angelegt, kann es zu Deadlocks kommen, wenn
  folgende Prerequirements scheitern, Nodes nach einem Reboot den Lock nicht
  wieder entfernen oder zu verschiedenen Reboot-Groups gehören.
* In dieser Implementierung wird ein zeitlicher Lock für 30 Minuten angelegt.
  Der Node erhält also ein "Reboot-Fenster". Startet der Node den eigenen
  Reboot, kann diesen aber nicht erfolgreich innerhalb des Reboot-Fensters
  abschließen, entsteht ein undefinierter Zustand.
* Weitere Reboots können durch das Prerequirement "Monitoring is green"
  abgefangen werden, aber dieser Zusammenhang ist ziemlich impliziet und wenig
  stabil.

#### Deactivate in loadbalancer

Es wird geprüft, ob genug Backends im Loadbalancer online sind, um den
derzeitigen Node abzumelden. Falls nicht, ist das Prerequirement NICHT erfüllt
und der Reboot wird abgebrochen. Anderenfalls wird der Node im Loadbalancer
abgemeldet.

#### Überlegungen

* Die Prüfung ist nicht atomar. Es kann zu Race-Conditions kommen, wenn mehrere
  Nodes den Zustand des Loadbalancers gleichzeitig prüfen.
* Es ist wichtig, den anfragenden Node in die Prüfung einzubeziehen. Bei der
  Prüfung der reinen Anzahl verfügbarer Backends kann es zu Deadlocks kommen,
  wenn weitere Prerequirements scheitern.
* Alternative: Loadbalncer-Config nutzen, die selbständig die Abwesenheit von
  Backends erkennt und eingehende Requests entsprechend umleitet.

#### Silencing

Der Node wird im Monitoring für 30 Minuten gesilenced, um während des Reboots
keine Alerts auszulösen. Ist der Reboot nach 30 Minuten nicht erfolgreich und
der Node nicht wieder erreichbar, kann das Monitoring nach Ablauf des
Silencings einen Alarm auslösen.

#### Weitere Prerequirements

Es können jederzeit weitere Prerequirements hinzugefügt werden, bspw.

* (lokal) Reboot nur zu bestimmten Uhrzeiten
* (lokal) Reboot nur, wenn lokale Datenbanken in redundantem Zustand sind
* (global) Reboot nur, wenn mindestens X Menschen Bereitschaft haben und eingreifen können
* (global, lokal) kein automatischer Reboot wirklich kritischer Systemkomponenten
* ...


## Beschränkungen

Das derzeitige Konzept enthält keine Lösungen, die den erfolgreichen Reboot orchestrieren. Es wird ausschließlich mit Reboot-Fenstern gearbeitet, die nach 30 Minuten auslaufen. Es ist unklar, wie die Nodes nach einem Reboot erneut an den Loadbalancern angemeldet werden.

Mögliche Ansätze:

* Systemd-Startscript, erneute Meldung an der API
* Loadbalancer-Config, die selbständig die Abwesenheit von Backends erkennt.
