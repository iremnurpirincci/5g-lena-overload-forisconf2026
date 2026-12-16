#!/usr/bin/env python3
"""Create scratch/nr-load-ext.cc from the unmodified cttc-nr-demo.cc (ns-3.49 + nr v5.3).
Every change is opt-in through a new command-line option whose default reproduces
cttc-nr-demo exactly (checked by re-running the main sweep). Usage: make_ext.py <demo.cc> <out.cc>"""
import sys
src = open(sys.argv[1]).read()

def rep(old, new, count=1):
    global src
    assert src.count(old) == count, (old, src.count(old))
    src = src.replace(old, new)

rep('NS_LOG_COMPONENT_DEFINE("CttcNrDemo");', 'NS_LOG_COMPONENT_DEFINE("NrLoadExt");')
rep('#include "ns3/nr-module.h"', '#include "ns3/nr-module.h"\n#include <iomanip>')
rep('    uint32_t lambdaBe = 10000;\n',
    '''    uint32_t lambdaBe = 10000;
    // ---- extensions (defaults = unmodified cttc-nr-demo) ----
    uint32_t lambdaBeVictim = 0;            // 0: all BE UEs use lambdaBe
    std::string beQos = "GBR_CONV_VOICE";   // or NGBR_VIDEO_TCP_DEFAULT
    std::string scheduler = "RR";           // RR/PF/MR -> NrMacSchedulerTdma{RR,PF,MR}
    double ueOffsetX = 0.0;                 // shift of the 3 m x 3 m UE area along x (m)
    std::string condition = "Default";      // Default | LOS | NLOS
    bool shadowing = false;
    double ueSpeed = 0.0;                   // m/s, UEs move along +y (time-varying fading)
    uint32_t chUpdateMs = 0;                // ThreeGppChannelModel::UpdatePeriod (ms)
    bool nrTraces = false;
''')
rep('    cmd.AddValue("simTime", "Simulation time", simTime);\n',
    '''    cmd.AddValue("simTime", "Simulation time", simTime);
    cmd.AddValue("appStart", "Start time of the UDP applications", udpAppStartTime);
    cmd.AddValue("lambdaBeVictim", "Packets/s for BE UEs with odd index; 0 = lambdaBe", lambdaBeVictim);
    cmd.AddValue("beQos", "QoS flow type of the BE flow: GBR_CONV_VOICE or NGBR_VIDEO_TCP_DEFAULT", beQos);
    cmd.AddValue("scheduler", "MAC scheduler: RR, PF or MR (NrMacSchedulerTdmaRR/PF/MR)", scheduler);
    cmd.AddValue("ueOffsetX", "Shift of the UE area along x (m)", ueOffsetX);
    cmd.AddValue("condition", "Channel condition: Default, LOS or NLOS", condition);
    cmd.AddValue("shadowing", "Enable shadowing in the pathloss model", shadowing);
    cmd.AddValue("ueSpeed", "UE speed in m/s (0 = static)", ueSpeed);
    cmd.AddValue("chUpdateMs", "ThreeGppChannelModel UpdatePeriod in ms (0 = never)", chUpdateMs);
    cmd.AddValue("nrTraces", "Enable the NR module traces (RxPacketTrace etc.)", nrTraces);
''')
rep('    Config::SetDefault("ns3::NrRlcUm::MaxTxBufferSize", UintegerValue(999999999));\n',
    '''    Config::SetDefault("ns3::NrRlcUm::MaxTxBufferSize", UintegerValue(999999999));
    if (chUpdateMs > 0)
    {
        Config::SetDefault("ns3::ThreeGppChannelModel::UpdatePeriod",
                           TimeValue(MilliSeconds(chUpdateMs)));
    }
    NS_ABORT_MSG_IF(beQos != "GBR_CONV_VOICE" && beQos != "NGBR_VIDEO_TCP_DEFAULT", "beQos");
    NS_ABORT_MSG_IF(scheduler != "RR" && scheduler != "PF" && scheduler != "MR", "scheduler");
''')
# UE container: use the grid UEs unless the geometry/mobility is changed
rep('''    NodeContainer ueLowLatContainer;
    NodeContainer ueVoiceContainer;

    for (uint32_t j = 0; j < gridScenario.GetUserTerminals().GetN(); ++j)
    {
        Ptr<Node> ue = gridScenario.GetUserTerminals().Get(j);''',
'''    NodeContainer ueLowLatContainer;
    NodeContainer ueVoiceContainer;
    NodeContainer ueNodes = gridScenario.GetUserTerminals();
    if (ueOffsetX != 0.0 || ueSpeed > 0.0)
    {
        // Same random (x, y) draws as the grid helper, shifted by ueOffsetX; new nodes so that
        // a ConstantVelocity mobility model can be installed.
        NodeContainer moved;
        moved.Create(ueNodes.GetN());
        for (uint32_t j = 0; j < ueNodes.GetN(); ++j)
        {
            Vector p = ueNodes.Get(j)->GetObject<MobilityModel>()->GetPosition();
            Ptr<ConstantVelocityMobilityModel> mm = CreateObject<ConstantVelocityMobilityModel>();
            mm->SetPosition(Vector(p.x + ueOffsetX, p.y, p.z));
            mm->SetVelocity(Vector(0.0, ueSpeed, 0.0));
            moved.Get(j)->AggregateObject(mm);
        }
        ueNodes = moved;
    }

    for (uint32_t j = 0; j < ueNodes.GetN(); ++j)
    {
        Ptr<Node> ue = ueNodes.Get(j);''')
rep('channelHelper->ConfigureFactories("UMi", "Default", "ThreeGpp");',
    'channelHelper->ConfigureFactories("UMi", condition, "ThreeGpp");')
rep('    channelHelper->SetChannelConditionModelAttribute("UpdatePeriod", TimeValue(MilliSeconds(0)));',
    '''    if (condition == "Default") // AlwaysLos/NeverLos models have no UpdatePeriod attribute
    {
        channelHelper->SetChannelConditionModelAttribute("UpdatePeriod",
                                                         TimeValue(MilliSeconds(0)));
    }''')
rep('channelHelper->SetPathlossAttribute("ShadowingEnabled", BooleanValue(false));',
    'channelHelper->SetPathlossAttribute("ShadowingEnabled", BooleanValue(shadowing));')
rep('    idealBeamformingHelper->SetAttribute("BeamformingMethod",',
    '''    nrHelper->SetSchedulerTypeId(TypeId::LookupByName("ns3::NrMacSchedulerTdma" + scheduler));
    idealBeamformingHelper->SetAttribute("BeamformingMethod",''')
rep('    nrHelper->SetGnbBwpManagerAlgorithmAttribute("GBR_CONV_VOICE", UintegerValue(bwpIdForVoice));',
    '''    nrHelper->SetGnbBwpManagerAlgorithmAttribute("GBR_CONV_VOICE", UintegerValue(bwpIdForVoice));
    nrHelper->SetGnbBwpManagerAlgorithmAttribute("NGBR_VIDEO_TCP_DEFAULT",
                                                 UintegerValue(bwpIdForVoice));''')
rep('internet.Install(gridScenario.GetUserTerminals());', 'internet.Install(ueNodes);')
rep('endpointNodes.Add(gridScenario.GetUserTerminals());', 'endpointNodes.Add(ueNodes);')
rep('    NrQosFlow voiceFlow(NrQosFlow::GBR_CONV_VOICE);',
    '''    NrQosFlow voiceFlow(beQos == "GBR_CONV_VOICE" ? NrQosFlow::GBR_CONV_VOICE
                                                  : NrQosFlow::NGBR_VIDEO_TCP_DEFAULT);''')
rep('''        Address ueAddress = ueVoiceIpIface.GetAddress(i);''',
    '''        Address ueAddress = ueVoiceIpIface.GetAddress(i);
        uint32_t lam = (lambdaBeVictim > 0 && i % 2 == 1) ? lambdaBeVictim : lambdaBe;
        dlClientVoice.SetAttribute("Interval", TimeValue(Seconds(1.0 / lam)));''')
rep('    // nrHelper->EnableTraces();', '''    if (nrTraces)
    {
        nrHelper->EnableTraces();
    }''')
# write UE positions next to the FlowMonitor output
rep('    outFile.close();\n',
    '''    outFile.close();
    {
        std::ofstream pos((filename + ".pos").c_str(), std::ofstream::out | std::ofstream::trunc);
        pos << "type ip x y z d2D rnti\\n";
        for (uint32_t i = 0; i < ueLowLatContainer.GetN(); ++i)
        {
            Vector p = ueLowLatContainer.Get(i)->GetObject<MobilityModel>()->GetPosition();
            pos << "ULL " << ueLowLatIpIface.GetAddress(i) << " " << p.x << " " << p.y << " "
                << p.z << " " << std::sqrt(p.x * p.x + p.y * p.y) << " "
                << DynamicCast<NrUeNetDevice>(ueLowLatNetDev.Get(i))->GetRrc()->GetRnti() << "\\n";
        }
        for (uint32_t i = 0; i < ueVoiceContainer.GetN(); ++i)
        {
            Vector p = ueVoiceContainer.Get(i)->GetObject<MobilityModel>()->GetPosition();
            pos << "BE " << ueVoiceIpIface.GetAddress(i) << " " << p.x << " " << p.y << " "
                << p.z << " " << std::sqrt(p.x * p.x + p.y * p.y) << " "
                << DynamicCast<NrUeNetDevice>(ueVoiceNetDev.Get(i))->GetRrc()->GetRnti() << "\\n";
        }
    }
''')
open(sys.argv[2], "w").write(src)
print("ok")
