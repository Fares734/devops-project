# ZAP Scanning Report

ZAP by [Checkmarx](https://checkmarx.com/).


## Summary of Alerts

| Risk Level | Number of Alerts |
| --- | --- |
| High | 0 |
| Medium | 0 |
| Low | 0 |
| Informational | 2 |




## Insights

| Level | Reason | Site | Description | Statistic |
| --- | --- | --- | --- | --- |
| Low | Warning |  | ZAP warnings logged - see the zap.log file for details | 15    |
| Info | Informational | http://devops-control-plane:31472 | Percentage of responses with status code 2xx | 11 % |
| Info | Informational | http://devops-control-plane:31472 | Percentage of responses with status code 4xx | 88 % |
| Info | Informational | http://devops-control-plane:31472 | Percentage of endpoints with content type application/json | 100 % |
| Info | Informational | http://devops-control-plane:31472 | Percentage of endpoints with method GET | 50 % |
| Info | Informational | http://devops-control-plane:31472 | Percentage of endpoints with method POST | 50 % |
| Info | Informational | http://devops-control-plane:31472 | Count of total endpoints | 18    |







## Alerts

| Name | Risk Level | Number of Instances |
| --- | --- | --- |
| A Client Error response code was returned by the server | Informational | 16 |
| Non-Storable Content | Informational | 5 |




## Alert Detail



### [ A Client Error response code was returned by the server ](https://www.zaproxy.org/docs/alerts/100000/)



##### Informational (High)

### Description

A response code of 422 was returned by the server.
This may indicate that the application is failing to handle unexpected input correctly.
Raised by the 'Alert on HTTP Response Code Error' script

* URL: http://devops-control-plane:31472
  * Node Name: `http://devops-control-plane:31472`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://devops-control-plane:31472/
  * Node Name: `http://devops-control-plane:31472/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://devops-control-plane:31472/9085259964357642847
  * Node Name: `http://devops-control-plane:31472/9085259964357642847`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://devops-control-plane:31472/actuator/health
  * Node Name: `http://devops-control-plane:31472/actuator/health`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://devops-control-plane:31472/items/10
  * Node Name: `http://devops-control-plane:31472/items/10`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://devops-control-plane:31472/items/10/
  * Node Name: `http://devops-control-plane:31472/items/10/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://devops-control-plane:31472/items/9070563283670043973
  * Node Name: `http://devops-control-plane:31472/items/9070563283670043973`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://devops-control-plane:31472/computeMetadata/v1/
  * Node Name: `http://devops-control-plane:31472/computeMetadata/v1/ ()({"name":"ZAP","price":1.2,"description":Zaproxy alias impedit expedita quisquam pariatur exercitationem. Nemo rerum eveniet dolores rem quia dignissimos.})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://devops-control-plane:31472/items
  * Node Name: `http://devops-control-plane:31472/items ()({"name":"ZAP","price":1.2,"description":Zaproxy alias impedit expedita quisquam pariatur exercitationem. Nemo rerum eveniet dolores rem quia dignissimos.})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://devops-control-plane:31472/items/
  * Node Name: `http://devops-control-plane:31472/items/ ()({"name":"ZAP","price":1.2,"description":Zaproxy alias impedit expedita quisquam pariatur exercitationem. Nemo rerum eveniet dolores rem quia dignissimos.})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://devops-control-plane:31472/latest/meta-data/
  * Node Name: `http://devops-control-plane:31472/latest/meta-data/ ()({"name":"ZAP","price":1.2,"description":Zaproxy alias impedit expedita quisquam pariatur exercitationem. Nemo rerum eveniet dolores rem quia dignissimos.})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://devops-control-plane:31472/metadata/instance
  * Node Name: `http://devops-control-plane:31472/metadata/instance ()({"name":"ZAP","price":1.2,"description":Zaproxy alias impedit expedita quisquam pariatur exercitationem. Nemo rerum eveniet dolores rem quia dignissimos.})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://devops-control-plane:31472/metadata/v1
  * Node Name: `http://devops-control-plane:31472/metadata/v1 ()({"name":"ZAP","price":1.2,"description":Zaproxy alias impedit expedita quisquam pariatur exercitationem. Nemo rerum eveniet dolores rem quia dignissimos.})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://devops-control-plane:31472/opc/v1/instance/
  * Node Name: `http://devops-control-plane:31472/opc/v1/instance/ ()({"name":"ZAP","price":1.2,"description":Zaproxy alias impedit expedita quisquam pariatur exercitationem. Nemo rerum eveniet dolores rem quia dignissimos.})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://devops-control-plane:31472/opc/v2/instance/
  * Node Name: `http://devops-control-plane:31472/opc/v2/instance/ ()({"name":"ZAP","price":1.2,"description":Zaproxy alias impedit expedita quisquam pariatur exercitationem. Nemo rerum eveniet dolores rem quia dignissimos.})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://devops-control-plane:31472/openstack/latest/meta_data.json
  * Node Name: `http://devops-control-plane:31472/openstack/latest/meta_data.json ()({"name":"ZAP","price":1.2,"description":Zaproxy alias impedit expedita quisquam pariatur exercitationem. Nemo rerum eveniet dolores rem quia dignissimos.})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``


Instances: 16

### Solution



### Reference



#### CWE Id: [ 388 ](https://cwe.mitre.org/data/definitions/388.html)


#### WASC Id: 20

#### Source ID: 4

### [ Non-Storable Content ](https://www.zaproxy.org/docs/alerts/10049/)



##### Informational (Medium)

### Description

The response contents are not storable by caching components such as proxy servers. If the response does not contain sensitive, personal or user-specific information, it may benefit from being stored and cached, to improve performance.

* URL: http://devops-control-plane:31472/health
  * Node Name: `http://devops-control-plane:31472/health`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``
* URL: http://devops-control-plane:31472/items
  * Node Name: `http://devops-control-plane:31472/items`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``
* URL: http://devops-control-plane:31472/items/10
  * Node Name: `http://devops-control-plane:31472/items/10`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``
* URL: http://devops-control-plane:31472/openapi.json
  * Node Name: `http://devops-control-plane:31472/openapi.json`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``
* URL: http://devops-control-plane:31472/items
  * Node Name: `http://devops-control-plane:31472/items ()({"name":"ZAP","price":1.2,"description":Zaproxy alias impedit expedita quisquam pariatur exercitationem. Nemo rerum eveniet dolores rem quia dignissimos.})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``


Instances: 5

### Solution

The content may be marked as storable by ensuring that the following conditions are satisfied:
The request method must be understood by the cache and defined as being cacheable ("GET", "HEAD", and "POST" are currently defined as cacheable)
The response status code must be understood by the cache (one of the 1XX, 2XX, 3XX, 4XX, or 5XX response classes are generally understood)
The "no-store" cache directive must not appear in the request or response header fields
For caching by "shared" caches such as "proxy" caches, the "private" response directive must not appear in the response
For caching by "shared" caches such as "proxy" caches, the "Authorization" header field must not appear in the request, unless the response explicitly allows it (using one of the "must-revalidate", "public", or "s-maxage" Cache-Control response directives)
In addition to the conditions above, at least one of the following conditions must also be satisfied by the response:
It must contain an "Expires" header field
It must contain a "max-age" response directive
For "shared" caches such as "proxy" caches, it must contain a "s-maxage" response directive
It must contain a "Cache Control Extension" that allows it to be cached
It must have a status code that is defined as cacheable by default (200, 203, 204, 206, 300, 301, 404, 405, 410, 414, 501).

### Reference


* [ https://datatracker.ietf.org/doc/html/rfc7234 ](https://datatracker.ietf.org/doc/html/rfc7234)
* [ https://datatracker.ietf.org/doc/html/rfc7231 ](https://datatracker.ietf.org/doc/html/rfc7231)
* [ https://www.w3.org/Protocols/rfc2616/rfc2616-sec13.html ](https://www.w3.org/Protocols/rfc2616/rfc2616-sec13.html)


#### CWE Id: [ 524 ](https://cwe.mitre.org/data/definitions/524.html)


#### WASC Id: 13

#### Source ID: 3


