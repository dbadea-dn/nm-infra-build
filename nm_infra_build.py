from enum import Enum


class ConfigOp(Enum):
    ADD = "add"
    REMOVE = "remove"


class DeviceType(Enum):
    NE = "ne"
    NM = "nm"


class DeviceTier(Enum):
    """
    Devices are structured in to tiers: T1, T2, T3, T4, T4+.

    All tiers except T4 are connected to the out-of-band management network via mgmt0 interface.

    T4 is special because it contains NE devices whose management interface is
    in-band via special NE-NE-PUL INL function.

    There are no NM devices in T4 (tier refers to NE devices with in-band management).
    """

    T1 = "T1"
    T2 = "T2"
    T3 = "T3"
    T4_PLUS = "T4+"
    T4 = "T4"


class NmDeviceTier(Enum):
    NM = "nm"


class ConfigurationEntry:
    op: ConfigOp
    path: str
    data: str


type Configuration = list[ConfigurationEntry]


type ELEMENT_ID = str  # inventory element id (UUID)
type PTNII = str  # ...
type HOSTNAME = str  # device hostname in ATT format. Example: PST-M-AGG-03
type CLLI11 = str  # device CLLI
type CLLI8 = str  # site CLLI


# Ref: https://drivenets.atlassian.net/wiki/spaces/DAP/pages/6504939541/NM+InfraBuild+-+April+version#NE-device-with--static-IPv6-adddress-on-mgmt0
# There is Always an "irb11" interface on the NMS10 device that is used to connect to the mgmt0 interface of the NE device.
# TODO: write linter to check if: NE -> mgmt0 -> connected to NMS10 device and that NM has an "irb11" interface.
# TODO: does this always have to be NMS10 device?
class MgmtGatewayInfo:
    irb11_ipv6_address: str


class DeviceInfo:
    type: DeviceType
    element_id: ELEMENT_ID
    clli: CLLI11

    # Currently PTNII is not stored in the inventory.  It is present in the EHB
    # file and supposed to be used for updating the inventory - maybe in element
    # table but not sure which column will be used to store this value.
    ptnii: PTNII

    tier: DeviceTier


def cms_configure_device(element_id: ELEMENT_ID, configuration: Configuration) -> None:
    pass


def make_config_device_ne_management(
    device: DeviceInfo, mgmt_gateway: MgmtGatewayInfo
) -> Configuration:
    """
    Reference: https://drivenets.atlassian.net/wiki/spaces/DAP/pages/6504939541/NM+InfraBuild+-+April+version#NE-device-with--static-IPv6-adddress-on-mgmt0

    In this spec assumption is device PTNII is taken from the
    inventory.element.name but this is yet to be confirmed. For now just require
    PTNII is manually provided in the device info structure.

    {
        "op":"remove",
        "path":"/Device[device_name='<inventory.element.id>']",
        "data":"{\"tags\":[\"DAPTECH\"]}"
    },
    {
        "op":"add",
        "path":"/Device[device_name='<inventory.element.id>']",
        "data":"{\"system_name\":\"<inventory.element.name>\",\"tags\":[],\"clli\":\"<inventory.element.clli>\"}"
    },
    {
    "op":"add",
    "data":"{\"prefix\":\"::/0\",\"next_hop\": \"<ipv6_address_of_nms10_irb11_interface>\",\"address_family\":\"ipv6\"}",
    "path":"/RoutingInstance[name='mgmt0']/StaticRoute[name='mgmt0_ipv6_default']"
    }
    """
    assert device.type == DeviceType.NE
    # TODO: how to check it's Static IPv6 address on mgmt0?
    return [
        # Ensure the device is not tagged with DAPTECH
        ConfigurationEntry(
            op=ConfigOp.REMOVE,
            path=f"/Device[device_name='{device.element_id}']",
            data='{"tags":["DAPTECH"]}',
        ),
        # Setup the device name and CLLI
        ConfigurationEntry(
            op=ConfigOp.ADD,
            path=f"/Device[device_name='{device.element_id}']",
            data=f'{{"system_name":"{device.ptnii}","tags":[],"clli":"{device.clli}"}}',
        ),
        # Add the static route for the default IPv6 address
        ConfigurationEntry(
            op=ConfigOp.ADD,
            path="/RoutingInstance[name='mgmt0']/StaticRoute[name='mgmt0_ipv6_default']",
            data=f'{{"prefix":"::/0","next_hop": "{mgmt_gateway.irb11_ipv6_address}","address_family":"ipv6"}}',
        ),
    ]


type IP_MASK = str
type IP_ADDRESS = str


class EipamAllocation:
    mask: IP_MASK
    address: IP_ADDRESS


def make_config_device_ne_mgmt0_interface(
    device: DeviceInfo, eipam_allocation: EipamAllocation
) -> Configuration:
    """
    Reference: https://drivenets.atlassian.net/wiki/spaces/DAP/pages/6504939541/NM+InfraBuild+-+April+version#Interface-level-configuration

    {
        "op":"add",
        "data":"{\"tags\":[],\"type\":\"PHYSICAL\",\"role\":\"MANAGEMENT\",\"function\":\"OOB-MGMT\",\"interface_type\":\"mgmt\",\"enabled\": true}",
        "path":"/Interface[name='mgmt0']"
    },
    {
        "op":"add",
        "data":"{\"family\": \"IPv6\", \"is_primary\": true, \"prefix_length\": '<MASK FROM eipam request {CLLI}:{Zone}:{device}:{purpose}>'}",
        "path":"/Interface[name='mgmt0']/IPAddress[address='<ADDRESS FROM eipam request {CLLI}:{Zone}:{device}:{purpose}>']"
    }
    """
    assert device.type == DeviceType.NE
    return [
        ConfigurationEntry(
            op=ConfigOp.ADD,
            data='{"tags":[],"type":"PHYSICAL","role":"MANAGEMENT","function":"OOB-MGMT","interface_type":"mgmt","enabled": true}',
            path="/Interface[name='mgmt0']",
        ),
        ConfigurationEntry(
            op=ConfigOp.ADD,
            data=f'{{"family": "IPv6", "is_primary": true, "prefix_length": "{eipam_allocation.mask}"}}',
            path=f"/Interface[name='mgmt0']/IPAddress[address='{eipam_allocation.address}']",
        ),
    ]


class InlFunction(Enum):
    # TODO: check if there are more INL functions.
    NE_NE_PUL = "NE-NE-PUL"
    NE_NE_SL = "NE-NE-SL"
    NE_NE_UL = "NE-NE-UL"
    NE_NM_CONSOLE = "NE-NM-CONSOLE"
    NE_NM_OOB = "NE-NM-OOB"
    NE_NM_QSCOPETEST = "NE-NM-QSCOPETEST"
    NM_NM_AUL = "NM-NM-AUL"
    NM_NM_PUL = "NM-NM-PUL"
    NM_NM_SL = "NM-NM-SL"


class InlType(Enum):
    PEERLINK = "peerlink"
    SIDELINK = "sidelink"
    UPLINK = "uplink"


class CircuitInfo:
    """
    Comes from EHB addendum files.
    """

    inl_function: InlFunction
    inl_type: InlType
    bandwidth: int
    a_port_name: str
    z_port_name: str
    a_end_clli: CLLI11
    z_end_clli: CLLI11
    inl_description_a: str
    inl_description_z: str
    bundle_id: Optional[int] = None


class TargetEndpoint(Enum):
    """
    Which circuit/link endpoint is targeted by provisioning.
    """

    A = "a"
    Z = "z"


def make_config_device_ne_non_mgmt0_non_t4ppul(
    device: DeviceInfo, circuit: CircuitInfo, target_endpoint: TargetEndpoint
) -> Configuration:
    """
    Reference: https://drivenets.atlassian.net/wiki/spaces/DAP/pages/6504939541/NM+InfraBuild+-+April+version#Interface-level-configuration

    For T1/T2/T3/T4+ and INL-Function = NE-NE-* or T4+-excluding-NE-NE-PUL

    {
      "op":"add",
      "path":"/Device[device_name='<inventory.element.id>']",
      "data":"{\"tags\":[]}"
    },
    {
      "op":"add",
      "data":"{\"type\":\"PHYSICAL\",\"role\":\"INFRASTRUCTURE\",\"function\":\"<ehb_addendum.inl_type>\",\"link_type\":\"ge\",\"enabled\": true,\"description\":\"<ehb_addendum.inl_description>\"}",
      "path":"/Interface[name='<ehb_addendum.a/z_port_name>']"
    }
    """
    # TODO: validate there are no other NE-NE-* functions that we are not aware of yet.
    assert device.type == DeviceType.NE
    assert circuit.inl_function != InlFunction.NE_NE_PUL
    assert circuit.inl_function in [InlFunction.NE_NE_SL, InlFunction.NE_NE_UL]
    if target_endpoint == TargetEndpoint.A:
        assert circuit.a_end_clli == device.clli
    else:
        assert circuit.z_end_clli == device.clli

    port_name = (
        circuit.a_port_name
        if target_endpoint == TargetEndpoint.A
        else circuit.z_port_name
    )
    return [
        ConfigurationEntry(
            op=ConfigOp.ADD,
            path=f"/Device[device_name='{device.element_id}']",
            data='{"tags":[]}',
        ),
        ConfigurationEntry(
            op=ConfigOp.ADD,
            data=f'{{"type":"PHYSICAL","role":"INFRASTRUCTURE","function":"{circuit.inl_type}","link_type":"ge","enabled": true,"description":"{circuit.inl_description_a}"}}',
            path=f"/Interface[name='{port_name}']",
        ),
    ]


class TransceiverInfo:
    media_name: str
    center_frequency: int
    target_output_power: int


def make_config_device_ne_transceiver(
    device: DeviceInfo, transceiver: TransceiverInfo
) -> Configuration:
    """
    Reference: https://drivenets.atlassian.net/wiki/spaces/DAP/pages/6504939541/NM+InfraBuild+-+April+version#Transceiver-level-configuration

    ### Optical when applicable  from MOAFM flow
    {
      "op":"add",
      "data":"{\"media_name\": \"<media_name>\", \"center_frequency\": <center_frequency>, \"frequency_units\": \"ghz\",\"target_output_power\":<target_output_power>}",
      "path":"/Port[name='<port_aid>']/Transceiver[name='dco_transceiver']"
    },
    """
    assert device.type == DeviceType.NE
    return [
        ConfigurationEntry(
            op=ConfigOp.ADD,
            data=f'{{"media_name": "{transceiver.media_name}", "center_frequency": {transceiver.center_frequency}, "frequency_units": "ghz","target_output_power":{transceiver.target_output_power}}}',
            path=f"/Port[name='{transceiver.port_name}']/Transceiver[name='dco_transceiver']",
        ),
    ]


def network_infra_build(device: DeviceInfo):
    pass
