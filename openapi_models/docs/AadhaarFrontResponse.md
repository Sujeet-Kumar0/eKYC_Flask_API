# AadhaarFrontResponse


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**status** | **int** | 0 for success, -1 for failure | [optional] 
**message** | **str** |  | [optional] 
**data** | [**AadhaarFrontData**](AadhaarFrontData.md) |  | [optional] 

## Example

```python
from openapi_models.models.aadhaar_front_response import AadhaarFrontResponse

# TODO update the JSON string below
json = "{}"
# create an instance of AadhaarFrontResponse from a JSON string
aadhaar_front_response_instance = AadhaarFrontResponse.from_json(json)
# print the JSON string representation of the object
print(AadhaarFrontResponse.to_json())

# convert the object into a dict
aadhaar_front_response_dict = aadhaar_front_response_instance.to_dict()
# create an instance of AadhaarFrontResponse from a dict
aadhaar_front_response_from_dict = AadhaarFrontResponse.from_dict(aadhaar_front_response_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


