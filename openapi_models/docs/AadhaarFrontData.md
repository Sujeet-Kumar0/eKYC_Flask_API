# AadhaarFrontData


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**aadhaar_number** | **str** | Masked Aadhaar number (XXXX XXXX 1234) | [optional] 
**name** | **str** |  | [optional] 
**date_of_birth** | **str** |  | [optional] 
**gender** | **str** |  | [optional] 
**confidence** | **float** |  | [optional] 

## Example

```python
from openapi_models.models.aadhaar_front_data import AadhaarFrontData

# TODO update the JSON string below
json = "{}"
# create an instance of AadhaarFrontData from a JSON string
aadhaar_front_data_instance = AadhaarFrontData.from_json(json)
# print the JSON string representation of the object
print(AadhaarFrontData.to_json())

# convert the object into a dict
aadhaar_front_data_dict = aadhaar_front_data_instance.to_dict()
# create an instance of AadhaarFrontData from a dict
aadhaar_front_data_from_dict = AadhaarFrontData.from_dict(aadhaar_front_data_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


