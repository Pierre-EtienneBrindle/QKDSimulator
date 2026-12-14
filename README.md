# Quantum Key Distribution (QKD) Simulator
This projects provides code able to simulate QKD under different type of noisy environment using Qiskit, Numpy and Panda.

## How to install

## Project structure

## Documentation

### Class Diagram
Here is the full class diagram of the code base : 

```mermaid

classDiagram
    Recordable <|-- DistributionProtocol
    Recordable <|-- Environment
    Environment <|-- NoiselessEnvironment
    Environment <|-- SingleQubitDepolarization
    Environment <|-- SingleQubitAmplitudeDamping
    DistributionProtocol <|-- BB84KeyDistribution
    Environment <|-- BB84Eve
    DistributionProtocol <|-- TomamichelEtAlKeyDistribution
    Environment <|-- TomamichelEtAlEve
    Recordable <|-- ReconciliationProtocol
    namespace record_management{
        namespace interfaces{
            class Recordable{
                <<abstract>>
                +get_instance_from_params(params Dict~String,Any~) Recordable*$
                +get_name() String*$
                +get_all_param_and_values()*
            }
        }
    }

    namespace distribution{
        namespace core{
            class System{
                +DensityMatrix state
                +List~String~ labels
                +add_qubits(List~String~ labels) None
                +evolve(Kraus channel, List~String~ qargs) None
            }
        }

        namespace interfaces{

            class DistributionProtocol{
                <<abstract>>
                -float security
                -float correctness
                -float max_error_rate
                +DistributionProtocol(float security, float correctness, float max_error_rate)
                +compute_raw_keys(List~String~ measurements, List~String~ labels)* [String, String]
                +reset_internal_state() None*
                +apply_protocol_segment(int segment_number, System current_system)* [System, List~String~]
                +get_num_segments()* int
                +is_done(List~String~ measurements, List~String~ labels)* bool
                +get_max_key_length(float error_rate, int nb_bits_revealed)
            }

            class Environment{
                <<abstract>>
                +is_eve() bool*$
                +compute_eve_bits_from_measurements(List~String~ measurements, List~String~ labels)* String
                +apply_environment_after_segment(System system, int segment, List~String~ transmitted_qubits)* System
            }
        }

        namespace models{
            class NoiselessEnvironment{
                +NoiselessEnvironment()
            }
            class SingleQubitDepolarization{
                -float p
                +SingleQubitDepolarization(float p)
            }
            class SingleQubitAmplitudeDamping{
                -float p
                +SingleQubitAmplitudeDamping(float p)
            }

            class BB84KeyDistribution{
                -int target_key_size
                -int random_seed
                +BB84KeyDistribution(float security, float correctness, float max_error_rate, int target_key_size, int random_size)
                -filter_key_parts(List~String~ measurements, List~String~ labels) [List~String~, List~String~]
                -compute_error_rate_and_raw_keys(np.ndarray~[int], np.integers~ detection_subset, List~String~ alice_key_in, List~String~ bob_key_in) [String, String, float]
                -alice_state_preparation_channel() Kraus
                -bob_state_preparation_channel() Kraus
            }

            class BB84Eve{
                -float p
                -int seed
                +BB84Eve(float p, int seed)
                -eve_state_pseudo_measurement() Kraus
            }

            class TomamichelEtAlKeyDistribution{
                -int bloc_size
                -int detection_size
                -int random_seed
                +TomamichelEtAlKeyDistribution(float security, float correctness, float max_error_rate, int bloc_size, int detection_size, int random_seed)
                -compute_fluctuations() float
                -get_bloc_and_detection(List~String~ measurements, List~String~ labels) [List~int~, List~int~]
                -get_raw_keys_and_error_rate(List~String~ measurements, List~String~ labels, np.ndarray~[int], np.integer~ key_subset, List~int~ detection) [String, String, float]
                -compute_angle_for_base_choice() float
                -alice_state_preparation_channel() Kraus
                -bob_state_measurement_channel() Kraus
            }

            class TomamichelEtAlEve{
                -float p
                -int seed
                -int bloc_size
                -int detection_size
                +TomamichelEtAlEve(float probability, int seed, int bloc_size, int detection_size)
                -compute_angle_for_base_choice() float
                -eve_state_pseudo_measurement() Kraus
            }
        }

        namespace schema{
            class GenDistParams{
                <<enumeration>>
                +Sting SECURITY$
                +String CORRECTNESS$
                +String MAX_ERROR_RATE$
            }

            class DepolarizingParams{
                <<enumeration>>
                +String PROBABILITY$
            }

            class AmplitudeDampingParams{
                <<enumeration>>
                +String PROBABILITY
            }

            class BB84Params{
                <<enumeration>>
                +String TARGET_KEY_SIZE$
                +String RANDOM_SEED$
            }

            class BB84QubitLabels{
                <<enumeration>>
                +String ALICE_BIT_CHOICE$
                +String ALICE_BASE_CHOICE$
                +String TRANSMITTED$
                +String BOB_BASE_CHOICE$
            }

            class BB84EveParams{
                <<enumeration>>
                +String ATTACK_PROBABILITY$
                +String SEED
            }

            class BB84EveQubitLabels{
                <<enumeration>>
                +String EVE_COPY$
                +String EVE_BASE_CHOICE$
                +String EVE_ATTACK_CHOICE$
            }

            class TomamichelEtAlParams{
                <<enumeration>>
                +String BLOC_SIZE$
                +String DETECTION_SIZE$
                +String RANDOM_SEED$
            }

            class TomamichelEtAlQubitLabels{
                 <<enumeration>>
                +String ALICE_BIT_CHOICE$
                +String ALICE_BASE_CHOICE$
                +String TRANSMITTED$
                +String BOB_BASE_CHOICE$
            }

            class TomamichelEtAlEveParams{
                <<enumeration>>
                +String ATTACK_PROBABILITY$
                +String SEED$
                +String BLOC_SIZE$
                +String DETECTION_SIZE$
            }

            class TomamichelEtAlEveQubitLabels{
                <<enumeration>>
                +String EVE_COPY$
                +String EVE_BASE_CHOICE$
                +String EVE_ATTACK_CHOICE$
            }
        }

        namespace utils{
            class utils{
                +binary_entropy(float probability) float$
            }
        
        }
    }

    namespace reconciliation{
        namespace interfaces{
            class ReconciliationProtocol{
                <<abstract>>
                +reconciliate_keys(String alice_raw_key, String bob_raw_key, float error_rate, float correctness)* [String,String,int,Any]
            }
        }

        namespace models{
            class CascadeProtocol{
                -int seed
                -int number_of_passes
                -float alpha
                -float beta
                -int idx_pass_force_size
                +CascadeProtocol(int seed, int number_of_passes, float alpha, float beta, int idx_pass_force_size)
                -binary(List~int~ alice_key, List~int~ bob_key, Set~[int,...]~ subsets, [int, ...] indices) int$
                -do_cascade_first_pass(List~int~ alice_array, List~int~ bob_array, dict~int, Set~[int,...]~~)
            }
        }
    }

    namespace amplification{
        namespace interfaces{
            class AmplificationProtocol{
                <<abstract>>
                +get_name()* String
                +get_all_param_name_and_values()* List~[String, Any]~
                +amplify_keys(String alice_raw_key, String bob_raw_key)* [String,String]
            }
        }
    }


     namespace data_management{
        namespace models{
            class DataBase{
                + DataFrame run
                + DataFrame distribution_protocol
                + DataFrame distribution_params
                + DataFrame environment 
                + DataFrame environment_params
                + DataFrame reconciliation 
                + DataFrame reconciliation_protocol 
                + DataFrame reconciliation_params
                + DataFrame amplification
                + DataFrame amplification_protocol
                + DataFrame amplification_params
                + load_run(String protocol_name, String environment_name, String alice_key, String bob_key, String eve_info, float error_rate, int num_iterations) int
                + load_distribution_protocols(List&ltCallable&ltDictionary&ltString,Any&gt,DistributionProtocol&gt&gt distribution_protocols) None
                + load_distribution_params(int run_id, List~[String, Any]~ params) None
                + load_environments(List&ltCallable&ltDictionary&ltString,Any&gt,Environment&gt&gt environments) None
                + load_environments_params(int run_id, List~[String, Any]~ params) None
                + load_reconciliation_protocols(List&ltCallable&ltDictionary&ltString,Any&gt,ReconciliationProtocol&gt&gt reconciliation_protocols) None
                + load reconciliation(String protocol_name, int run_id, String alice_key, String bob_key) int
                + load reconciliation_params(int reconciliation_id, List~[String, Any] params) None
                + load_amplification_protocols(List&ltCallable&ltDictionary&ltString,Any&gt,AmplificationProtocol&gt&gt amplification_protocols) None
                + load_amplification(String protocol_name, int reconciliation_id, String alice_key, String bob_key) int
                + load_amplification_params(int amplification_id, List~[String ,Any] params) None
            }
        }

        namespace schema{
            class DistProtCols{
                <<enumeration>>
                +NAME$
                +CONSTRUCTOR$
            }

            class RunCols{
                <<enumeration>>
                +ID$
                +PROTOCOL_NAME$
                +ENVIRONMENT_NAME$
                +ALICE_KEY$
                +BOB_KEY$
                +EVE_INFO$
                +ERROR_RATE$
                +NUM_ITERATIONS$
            }

            class DistParamsCols{
                <<enumeration>>
                +RUN_ID$
                +NAME$
                +VALUE$
            }

            class EnvCols{
                <<enumeration>>
                +NAME$
                +CONSTRUCTOR$
            }

            class EnvParamsCols{
                <<enumeration>>
                +RUN_ID$
                +NAME$
                +VALUE$
            }

            class RecProtCols{
                <<enumeration>>
                +NAME$
                +CONSTRUCTOR$
            }

            class RecCols{
                <<enumeration>>
                +ID$
                +PROTOCOL_NAME$
                +RUN_ID$
                +ALICE_KEY$
                +BOB_KEY$
            }

            class RecParamsCols{
                <<enumeration>>
                +RECONCILIATION_ID$
                +NAME$
                +VALUE$
            }

            class AmpProtCols{
                <<enumeration>>
                +NAME$
                +CONSTRUCTOR$
            }

            class AmpCols{
                <<enumeration>>
                +ID$
                +PROTOCOL_NAME$
                +RECONCILIATION_ID$
                +ALICE_KEY$
                +BOB_KEY$
            }

            class AmpParamsCols{
                <<enumeration>>
                +AMPLIFICATION_ID$
                +NAME$
                +VALUE$
            }

            class DataBaseFileNames{
                <<enumeration>>
                +RUN$
                +DISTRIBUTION_PARAMETERS$
                +ENVIRONMENT_PARAMETERS$
                +RECONCILIATION$
                +RECONCILIATION_PARAMETERS$
                +AMPLIFICATION$
                +AMPLIFICATION_PARAMETERS$
            }
        }

        namespace utils{
            class utils{
            + save_db_in_folder(DataBase db, Path folder_path)$ None
            + load_db_from_folder(Path folder_path)$ DataBase
            }
        }
    }


```
### Entity Relationship Diagram (ERD)
Here is the entity relationship diagram of the different DataFrames of the `DataBase` class: 

```mermaid
---
    config : 
        layout : elk
---
erDiagram

    run }o -- || distribution_protocol : "uses"
    run }o -- || environment : "uses"
    run || -- o{ distribution_params : "may have"
    run || -- o{ environment_params : "may have"
    reconciliation }o -- || run : "reconciles keys of"
    reconciliation }o -- || reconciliation_protocol : "uses"
    reconciliation || -- o{ reconciliation_params : "may have"
    amplification }o -- || reconciliation : "amplifies keys' secrecy of"
    amplification }o -- || amplification_protocol : "uses"
    amplification || -- o{ amplification_params : "may have"

    distribution_protocol{
        String name PK
        Callable~Dictionary~String-Any~-DistributionProtocol~ constructor
    }

    run{
        int id PK
        String protocol_name FK
        String environment_name
        String alice_key
        String bob_key
        String eve_info
        float error_rate
        int num_iterations
    }

    distribution_params{
        int run_id PK,FK
        String name Pk
        Any value
    }

    environment{
        String name PK
        Callable~Dictionary~String-Any~-Environment~ constructor
    }


    environment_params{
        int run_id PK,FK
        String name PK
        Any value
    }

    reconciliation{
        int id PK
        String protocol_name FK
        int run_id FK
        String? Alice_key
        String? Bob_key
    }

    reconciliation_protocol{
        String name PK
        Callable~Dictionary~String-Any~-ReconciliationProtocol~ constructor
    }

    reconciliation_params{
        int reconciliation_id PK,FK
        String name PK
        Any value
    }

    amplification{
        int id PK
        String protocol_name FK
        int reconciliation_id FK
        String? alice_key
        String? bob_key
    }

    amplification_protocol{
        String name PK
        Callable~Dictionary~String-Any~-AmplificationProtocol~ constructor
    }

    amplification_params{
        int amplification_id PK,FK
        String name PK
        Any value
    }
```

### How to use ?

#### How to add new QKD protocols

#### How to add new environments

#### How to run a simulation

#### How to add new information reconciliations protocols

#### How to add new privacy amplification protocols 